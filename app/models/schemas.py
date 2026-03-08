from pydantic import BaseModel, EmailStr, Field  

class UserRegister(BaseModel):   
    email: EmailStr                     
    password: str = Field(
        min_length=8,                   
        description="Must be at least 8 characters"
    )


class UserLogin(BaseModel):
    email: EmailStr
    password: str                     

class TokenResponse(BaseModel):
    access_token: str                   
    token_type: str = "bearer"         

class UserResponse(BaseModel):
    id: int
    email: str
    is_active: bool
