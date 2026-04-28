"""Request/response schemas for user-related API endpoints."""

from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    """Payload for POST /api/auth/register."""
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    """Payload for POST /api/auth/login."""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """User data returned in API responses — password excluded."""
    id: str
    name: str
    email: str
    role: str
    created_at: datetime
    is_active: bool


class UserUpdate(BaseModel):
    """Payload for PATCH /api/users/{user_id} (admin only)."""
    name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class TokenResponse(BaseModel):
    """JWT token returned after successful login."""
    access_token: str
    token_type: str = "bearer"
