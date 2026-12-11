"""Esquemas de reseteo de contraseña."""

from pydantic import BaseModel, EmailStr, Field


class PasswordResetOut(BaseModel):
    """Respuesta del flujo de reseteo.

    Cuando el email está desactivado (`ENABLE_EMAIL_FLOWS=false`) el token se
    devuelve en la respuesta para que un administrador pueda completar el alta.
    """

    message: str
    token: str | None = None


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=256)


class ForgotPasswordIn(BaseModel):
    email: EmailStr
