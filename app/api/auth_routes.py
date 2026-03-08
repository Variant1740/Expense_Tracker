from fastapi import APIRouter, Depends, HTTPException, status 
from fastapi.security import OAuth2PasswordRequestForm         
from sqlmodel import Session, select                      

from app.db.database import get_session                       
from app.models.user import User                              
from app.models.schemas import UserRegister, TokenResponse, UserResponse  
from app.utils.auth import hash_password, verify_password, create_access_token  
from app.utils.logger import logger                         

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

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

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT token"
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),  
    session: Session = Depends(get_session)
):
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

    if not verify_password(form_data.password, user.hashed_password): 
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
