from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SignupRequest(BaseModel):
    """Payload for email/password registration."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)


class LoginRequest(BaseModel):
    """Payload for email/password login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GoogleAuthRequest(BaseModel):
    """Payload containing a Google Identity Services ID token."""

    credential: str = Field(min_length=10)


class UserResponse(BaseModel):
    """Public user profile returned by auth endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: Optional[str] = None
    auth_provider: str
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    """Response returned upon successful login, signup, or Google Sign-In."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MessageResponse(BaseModel):
    """Simple status message response."""

    message: str
