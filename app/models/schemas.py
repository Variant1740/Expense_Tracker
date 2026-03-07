from pydantic import BaseModel, EmailStr, Field  # BaseModel: base for request/response schemas;
                                                  # EmailStr: validates that a string is a properly formatted email address;
                                                  # Field: adds constraints and metadata to fields
                                                  # Note: EmailStr requires 'pip install pydantic[email]' (email-validator package)
                                                  # Reference: https://docs.pydantic.dev/latest/api/networks/#pydantic.networks.EmailStr


# ── Request Schemas ────────────────────────────────────────────────────────────
# These are the shapes of data the CLIENT sends TO the API.
# Kept separate from the SQLModel User table model to follow the
# "schema separation" principle — never expose DB internals directly.
# Reference: https://fastapi.tiangolo.com/tutorial/sql-databases/#create-the-data-models

class UserRegister(BaseModel):
    """Request body for POST /auth/register"""
    email: EmailStr                     # Pydantic validates email format automatically (e.g. rejects "notanemail")
    password: str = Field(
        min_length=8,                   # Enforces a minimum password length of 8 characters at the API layer,
                                        # before the password even reaches the hashing function
        description="Must be at least 8 characters"
    )


class UserLogin(BaseModel):
    """Request body for POST /auth/login"""
    email: EmailStr
    password: str                       # No min_length here — if it's wrong, we return 401, not 422


# ── Response Schemas ───────────────────────────────────────────────────────────
# These define what the API sends BACK to the client.

class TokenResponse(BaseModel):
    """
    Returned after a successful login.
    The client stores this token and sends it in the Authorization header
    on every subsequent request:  Authorization: Bearer <access_token>
    """
    access_token: str                   # The signed JWT string
    token_type: str = "bearer"          # OAuth2 convention: always "bearer" for JWT tokens
                                        # Reference: https://oauth.net/2/bearer-tokens/


class UserResponse(BaseModel):
    """
    Safe public representation of a User — returned after registration.
    Never includes hashed_password or other sensitive DB fields.
    """
    id: int
    email: str
    is_active: bool
