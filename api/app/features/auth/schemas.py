from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    """Schema for authentication token response."""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Schema for data stored in JWT token."""
    user_id: Optional[str] = None


class UserLogin(BaseModel):
    """Schema for user login request."""
    email: EmailStr
    password: str


class UserRegister(BaseModel):
    """Schema for user registration request."""
    email: EmailStr
    password: str
    name: Optional[str] = None


class ApiKeyCreate(BaseModel):
    """Schema for API key creation request."""
    name: str = Field(..., description="A friendly name for the API key")


class ApiKeyResponse(BaseModel):
    """Schema for API key response (includes plaintext key ONLY on creation)."""
    id: str
    name: str
    key: str
    prefix: str
    created_at: str
    expires_at: Optional[str] = None


class UserResponse(BaseModel):
    """Schema for user public profile."""
    id: str
    email: EmailStr
    name: Optional[str] = None
    provider: str
    subscription_tier: str
    is_active: bool

