import os                                           # os.getenv(): reads environment variables
from datetime import datetime, timedelta, timezone  # datetime: for token expiry timestamps;
                                                    # timedelta: represents a duration (e.g. 30 minutes);
                                                    # timezone: used to make datetimes timezone-aware (UTC)
from typing import Optional                         # Optional[str]: the token decode may return None on failure

from dotenv import load_dotenv                      # load_dotenv(): reads the .env file and loads its values
                                                    # into environment variables so os.getenv() can access them.
                                                    # Reference: https://pypi.org/project/python-dotenv/
from jose import JWTError, jwt                      # python-jose: JWT encoding/decoding library
from passlib.context import CryptContext            # passlib: password hashing library
from fastapi import Depends, HTTPException, status  # Depends: dependency injection;
                                                    # HTTPException: HTTP error responses;
                                                    # status: named HTTP status code constants
from fastapi.security import OAuth2PasswordBearer  # Extracts Bearer token from Authorization header
from sqlmodel import Session, select                # Session: DB session; select: query builder

from app.models.user import User                    # The User DB table model
from app.db.database import get_session             # Session dependency


# ── Load environment variables ─────────────────────────────────────────────────
# load_dotenv() reads the .env file in the project root and loads its key=value pairs
# into the process's environment variables. This MUST be called before os.getenv()
# otherwise the .env file values won't be available yet.
load_dotenv()


# ── Configuration ──────────────────────────────────────────────────────────────
# SECRET_KEY is now loaded from the .env file instead of being hardcoded.
# This means it never appears in the source code and is safe to push to GitHub.
# If the .env file is missing or SECRET_KEY is not set, this will be None
# and the app will fail to sign tokens — which is intentional (fail loudly).
# Reference: https://12factor.net/config
SECRET_KEY = os.getenv("SECRET_KEY")               # Reads SECRET_KEY from the .env file

ALGORITHM = "HS256"                                 # HMAC-SHA256: symmetric signing algorithm.
                                                    # Both signing and verification use the same SECRET_KEY.
                                                    # Reference: https://jwt.io/introduction

ACCESS_TOKEN_EXPIRE_MINUTES = 30                    # Token lifetime: 30 minutes is a common default.
                                                    # Shorter = more secure; Longer = better UX.


# ── Password Hashing ───────────────────────────────────────────────────────────
# bcrypt is the industry-standard algorithm for hashing passwords.
# It is intentionally slow to resist brute-force attacks.
# 'deprecated="auto"' means passlib will automatically flag old/weak hashes for rehashing.
# Reference: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── OAuth2 Scheme ──────────────────────────────────────────────────────────────
# tokenUrl tells FastAPI where clients POST to get a token.
# The scheme extracts the Bearer token from the Authorization header on protected routes.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ── Password utilities ─────────────────────────────────────────────────────────

def hash_password(plain_password: str) -> str:
    """
    Hashes a plain-text password using bcrypt.
    Each call produces a different hash (due to a random salt) even for the same password,
    which prevents rainbow table attacks.
    """
    return pwd_context.hash(plain_password)     # passlib handles salt generation internally


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain-text password against a stored bcrypt hash.
    Returns True if they match, False otherwise.
    passlib extracts the salt from the stored hash and applies it correctly.
    """
    return pwd_context.verify(plain_password, hashed_password)


# ── JWT utilities ──────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a signed JWT access token.
    The payload contains {"sub": user_email, "exp": expiry_timestamp}.
    'sub' (subject) is a standard JWT claim for identifying the token's owner.
    Reference: https://datatracker.ietf.org/doc/html/rfc7519#section-4.1
    """
    to_encode = data.copy()                     # Copy to avoid mutating the caller's dict

    expire = datetime.now(timezone.utc) + (     # Always use UTC to avoid timezone bugs
        expires_delta if expires_delta
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire                   # 'exp': standard JWT claim checked automatically on decode

    return jwt.encode(
        to_encode,
        SECRET_KEY,                             # The secret loaded from .env — never hardcoded
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> Optional[str]:
    """
    Decodes and validates a JWT token.
    Returns the email (subject) if valid, or None if invalid/expired.
    python-jose automatically validates the signature and expiry.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: Optional[str] = payload.get("sub")   # 'sub' holds the user's email
        return email
    except JWTError:
        return None     # Token is invalid, expired, or tampered with


# ── FastAPI Dependency: get current user from token ────────────────────────────

def get_current_user(
    token: str = Depends(oauth2_scheme),        # Extracts Bearer token from Authorization header
    session: Session = Depends(get_session)     # Injects a fresh DB session for the user lookup
) -> User:
    """
    FastAPI dependency that protects routes by validating the JWT and returning the current User.
    Raises 401 at any failure point — invalid token, expired token, or deleted user.
    Reference: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},     # RFC 6750: required header with 401 responses
    )

    email = decode_access_token(token)
    if email is None:                               # Token was invalid or expired
        raise credentials_exception

    user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if user is None:                                # User was deleted after token was issued
        raise credentials_exception

    if not user.is_active:                          # Account is deactivated — deny access
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated"
        )

    return user     # The authenticated User object is injected into the route handler
