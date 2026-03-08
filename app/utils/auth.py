import os                                          
from datetime import datetime, timedelta, timezone  
from typing import Optional                         
from dotenv import load_dotenv                      
from jose import JWTError, jwt                      
from passlib.context import CryptContext          
from fastapi import Depends, HTTPException, status  
from fastapi.security import OAuth2PasswordBearer  
from sqlmodel import Session, select               

from app.models.user import User                    
from app.db.database import get_session            

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")               
ALGORITHM = "HS256"                                 # HMAC-SHA256: symmetric signing algorithm.
                                                    # Both signing and verification use the same SECRET_KEY

ACCESS_TOKEN_EXPIRE_MINUTES = 30                    
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)    

def verify_password(plain_password: str, hashed_password: str) -> bool:
    
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()                     # Copy to avoid mutating the caller's dict

    expire = datetime.now(timezone.utc) + (     # used UTC to avoid timezone bugs
        expires_delta if expires_delta
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire                  

    return jwt.encode(
        to_encode,
        SECRET_KEY,                             
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: Optional[str] = payload.get("sub")   # 'sub' holds the user's email
        return email
    except JWTError:
        return None     # Token is invalid, expired, or tampered with

def get_current_user(
    token: str = Depends(oauth2_scheme),        # Extracts Bearer token from Authorization header
    session: Session = Depends(get_session)    
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},    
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

    return user   
