"""Gestión de tokens de reseteo de contraseña, persistidos y con caducidad."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.password_reset_token import PasswordResetToken


def _a_utc(valor: datetime) -> datetime:
    """Normaliza un datetime a UTC; SQLite devuelve valores naive."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=UTC)
    return valor.astimezone(UTC)


def _hash_token(token: str) -> str:
    """Hash SHA-256 en hex del token; en claro nunca se persiste."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_reset_token(db: Session, user_id: int) -> str:
    """Crea un token de reseteo de un solo uso para `user_id` y lo devuelve en claro.

    No hace commit: el llamador decide cuándo confirmar.
    """
    ahora = datetime.now(UTC)
    # Invalida los pendientes del usuario marcándolos usados (más auditable que borrar).
    for pendiente in db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        )
    ):
        pendiente.used_at = ahora
    # Purga en Python: SQLite devuelve datetimes naive y la comparación debe ser portable.
    for existente in db.scalars(select(PasswordResetToken)):
        if _a_utc(existente.expires_at) < ahora:
            db.delete(existente)
    token = secrets.token_urlsafe(32)
    db.add(
        PasswordResetToken(
            user_id=user_id,
            token_hash=_hash_token(token),
            expires_at=ahora + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES),
        )
    )
    db.flush()
    return token


def consume_reset_token(db: Session, token: str) -> int | None:
    """Consume el token de reseteo y devuelve el `user_id`, o `None` si no es válido.

    No hace commit: el llamador decide cuándo confirmar.
    """
    ahora = datetime.now(UTC)
    registro = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == _hash_token(token))
    )
    if registro is None:
        return None
    if registro.used_at is not None or _a_utc(registro.expires_at) <= ahora:
        return None
    registro.used_at = ahora
    db.flush()
    return registro.user_id