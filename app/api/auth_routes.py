from fastapi import APIRouter, Depends, HTTPException, status  # APIRouter: groups related routes;
                                                               # Depends: dependency injection;
                                                               # HTTPException: structured HTTP error responses;
                                                               # status: named HTTP status code constants
from fastapi.security import OAuth2PasswordRequestForm         # OAuth2PasswordRequestForm: tells Swagger UI to show
                                                               # a proper username/password login form instead of JSON.
                                                               # This is what makes the 🔒 Authorize button work.
                                                               # Reference: https://fastapi.tiangolo.com/tutorial/security/simple-oauth2/
from sqlmodel import Session, select                           # Session: DB session; select: query builder

from app.db.database import get_session                        # DB session dependency
from app.models.user import User                               # User SQLModel table
from app.models.schemas import UserRegister, TokenResponse, UserResponse  # Request/response schemas
from app.utils.auth import hash_password, verify_password, create_access_token  # Auth utility functions
from app.utils.logger import logger                            # Loguru logger


# ── Router ────────────────────────────────────────────────────────────────────
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ── Register ──────────────────────────────────────────────────────────────────

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account"
)
def register(
    body: UserRegister,
    session: Session = Depends(get_session)
):
    """
    Creates a new user account.
    - Rejects duplicate emails with 409 Conflict.
    - Hashes the password before storing — the plain-text password never touches the DB.
    """
    existing = session.exec(
        select(User).where(User.email == body.email)
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account with email '{body.email}' already exists"
        )

    new_user = User(
        email=body.email,
        hashed_password=hash_password(body.password),   # NEVER store body.password directly
        is_active=True,
        is_superuser=False
    )

    session.add(new_user)
    session.commit()
    session.refresh(new_user)

    logger.success(f"New user registered: {new_user.email} (id={new_user.id})")

    return UserResponse(
        id=new_user.id,
        email=new_user.email,
        is_active=new_user.is_active
    )


# ── Login ─────────────────────────────────────────────────────────────────────

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT token"
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),  # OAuth2PasswordRequestForm: reads 'username' and 'password'
                                                        # from a form submission instead of JSON body.
                                                        # This is the standard OAuth2 format that Swagger UI
                                                        # uses when you click the 🔒 Authorize button.
                                                        # Note: the field is called 'username' in the form
                                                        # but we treat it as an email address.
    session: Session = Depends(get_session)
):
    """
    Authenticates a user and issues a signed JWT access token.
    Uses OAuth2 form format so Swagger UI's Authorize button works correctly.
    The client must attach the token to every subsequent request:
        Authorization: Bearer <access_token>
    Reference: https://jwt.io/introduction
    """
    # form_data.username is the email — OAuth2 spec uses 'username' but we store emails
    user = session.exec(
        select(User).where(User.email == form_data.username)    # form_data.username contains the email
    ).first()

    invalid_credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if user is None:
        logger.warning(f"Login attempt for non-existent email: {form_data.username}")
        raise invalid_credentials_error

    if not verify_password(form_data.password, user.hashed_password):  # bcrypt comparison
        logger.warning(f"Failed login attempt for: {form_data.username}")
        raise invalid_credentials_error

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated"
        )

    access_token = create_access_token(data={"sub": user.email})

    logger.success(f"User logged in: {user.email}")

    return TokenResponse(access_token=access_token)
