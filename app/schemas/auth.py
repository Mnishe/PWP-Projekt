from pydantic import BaseModel, EmailStr, Field, SecretStr

from app.schemas.common import InputModel


class AuthCredentials(InputModel):
    email: EmailStr = Field(max_length=255)
    password: SecretStr = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: int
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: int
    email: EmailStr
