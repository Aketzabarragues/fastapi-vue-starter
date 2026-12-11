"""Esquemas de usuario."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

UserRole = Literal["admin", "editor", "viewer"]


class UserBase(BaseModel):
    email: EmailStr
    full_name: str | None = Field(default=None, max_length=255)
    role: UserRole = "viewer"


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=256)


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=255)
    role: UserRole | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=256)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str | None
    role: UserRole
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AdminPasswordReset(BaseModel):
    new_password: str = Field(min_length=8, max_length=256)


class PasswordResetRequest(BaseModel):
    """Reseteo de contraseña administrativo (SMTP desactivado)."""

    user_id: int
    new_password: str = Field(min_length=8, max_length=256)
