"""Utilidades de seguridad: hashing, JWT, cookies, rate limit y tokens de un solo uso."""

from __future__ import annotations

import secrets
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt
from fastapi import Response
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"

ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"
RESET_TOKEN_COOKIE = "reset_token"

password_hash = PasswordHash.recommended()

ACCESS_TOKEN_EXPIRES_SECONDS = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


# --------------------------------------------------------------------------- #
# Hashing
# --------------------------------------------------------------------------- #
def hash_password(password: str) -> str:
    """Hash Argon2id de una contraseña en claro."""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Comprueba una contraseña en claro contra su hash Argon2id."""
    try:
        return password_hash.verify(password, hashed_password)
    except Exception:
        return False


# --------------------------------------------------------------------------- #
# Tokens JWT
# --------------------------------------------------------------------------- #
def _create_token(subject: str, expires_delta: timedelta, token_type: str) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(subject: str | int) -> str:
    """Access token de vida corta (15 min por defecto)."""
    return _create_token(
        str(subject),
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "access",
    )


def create_refresh_token(subject: str | int) -> str:
    """Refresh token de vida larga (7 días por defecto)."""
    return _create_token(
        str(subject),
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "refresh",
    )


def decode_token(token: str, expected_type: str | None = None) -> dict[str, Any]:
    """Decodifica y valida un JWT. Lanza `jwt.PyJWTError` si es inválido o ha expirado."""
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    if expected_type is not None and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Tipo de token inesperado: {payload.get('type')}")
    return payload


# --------------------------------------------------------------------------- #
# Cookies
# --------------------------------------------------------------------------- #
def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Fija las cookies de sesión (HttpOnly, SameSite=Lax)."""
    secure = settings.COOKIE_SECURE or settings.is_production
    max_age = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    response.set_cookie(
        ACCESS_TOKEN_COOKIE,
        access_token,
        httponly=True,
        secure=secure,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        REFRESH_TOKEN_COOKIE,
        refresh_token,
        httponly=True,
        secure=secure,
        samesite=settings.COOKIE_SAMESITE,
        max_age=max_age,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Elimina las cookies de sesión y de reseteo."""
    for name in (ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE, RESET_TOKEN_COOKIE):
        response.delete_cookie(name, path="/")


# --------------------------------------------------------------------------- #
# Rate limiting
# --------------------------------------------------------------------------- #
_attempts: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(key: str) -> tuple[bool, int]:
    """Comprueba el límite de intentos fallidos para `key`.

    Devuelve `(permitido, segundos_restantes)`; `permitido=False` cuando la ventana
    de intentos fallidos sigue abierta.
    """
    now = time.monotonic()
    window = settings.LOGIN_ATTEMPT_WINDOW_SECONDS
    bucket = _attempts[key]
    while bucket and now - bucket[0] > window:
        bucket.popleft()
    if len(bucket) >= settings.LOGIN_MAX_ATTEMPTS:
        retry_after = int(window - (now - bucket[0])) + 1
        return False, max(retry_after, 1)
    return True, 0


def register_failed_attempt(key: str) -> None:
    """Registra un intento fallido para `key`."""
    _attempts[key].append(time.monotonic())


def reset_rate_limit(key: str) -> None:
    """Limpia el contador de intentos de `key`."""
    _attempts.pop(key, None)


# --------------------------------------------------------------------------- #
# Tokens de un solo uso (reset de contraseña)
# --------------------------------------------------------------------------- #
_reset_tokens: dict[str, dict[str, Any]] = {}


def create_reset_token(user_id: int) -> str:
    """Genera un token opaco de un solo uso para el reseteo de contraseña."""
    token = secrets.token_urlsafe(32)
    _reset_tokens[token] = {"user_id": user_id, "created_at": time.time(), "used": False}
    return token


def consume_reset_token(token: str) -> int | None:
    """Consume un token de reseteo y devuelve el `user_id` asociado, o `None`."""
    entry = _reset_tokens.get(token)
    if entry is None or entry["used"]:
        return None
    entry["used"] = True
    return int(entry["user_id"])


def purge_expired_reset_tokens(ttl_seconds: int = 3600) -> None:
    """Elimina tokens de reseteo caducados."""
    now = time.time()
    expired = [t for t, e in _reset_tokens.items() if now - e["created_at"] > ttl_seconds]
    for token in expired:
        _reset_tokens.pop(token, None)


AuthMode = Literal["jwt_cookie", "local_desktop"]
