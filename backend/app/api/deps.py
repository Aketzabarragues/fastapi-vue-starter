"""Dependencias compartidas por los endpoints."""

from collections.abc import Callable, Sequence
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE, decode_token
from app.db.session import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]

# `::ffff:127.0.0.1` es la forma IPv4-mapped del loopback que algunos servidores
# ASGI reportan; es la misma máquina, se acepta.
LOCAL_DESKTOP_ALLOWED_HOSTS = frozenset({"127.0.0.1", "::1", "::ffff:127.0.0.1"})


def _unauthorized(detail: str = "No autenticado") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    request: Request,
    db: DbSession,
    token: Annotated[str | None, Depends(oauth2_scheme)] = None,
) -> User:
    """Resuelve el usuario actual a partir del token JWT.

    Soporta `jwt_cookie` (cookie `access_token` o cabecera `Authorization`) y
    `local_desktop`, donde la aplicación local usa una sesión de usuario único
    y no exige credenciales.
    """
    raw_token = token or request.cookies.get(ACCESS_TOKEN_COOKIE)

    if settings.AUTH_MODE == "local_desktop":
        host = request.client.host if request.client else None
        if host not in LOCAL_DESKTOP_ALLOWED_HOSTS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Modo local solo accesible desde esta máquina",
            )
        user = db.query(User).order_by(User.id).first()
        if user is None:
            raise _unauthorized("Sesión local sin usuario configurado")
        return user

    if not raw_token:
        raise _unauthorized()

    try:
        payload = decode_token(raw_token, expected_type="access")
    except jwt.PyJWTError:
        raise _unauthorized("Token inválido o expirado") from None

    user_id = payload.get("sub")
    if user_id is None:
        raise _unauthorized("Token sin sujeto")

    user = db.get(User, int(user_id))
    if user is None or not user.is_active:
        raise _unauthorized("Usuario no encontrado o inactivo")
    if payload.get("tv") != user.token_version:
        raise _unauthorized("Sesión revocada")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[[User], User]:
    """Dependencia que exige que el usuario tenga alguno de los roles indicados."""

    def _dependency(current_user: CurrentUser) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permisos insuficientes para esta operación",
            )
        return current_user

    return _dependency


def require_admin(current_user: CurrentUser) -> User:
    """Atajo para exigir el rol `admin`."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol admin",
        )
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]


def get_refresh_token(request: Request) -> str | None:
    """Lee el refresh token de la cookie de la petición."""
    return request.cookies.get(REFRESH_TOKEN_COOKIE)


def require_roles_any(roles: Sequence[str]) -> Callable[[User], User]:
    """Variante de `require_roles` que acepta una secuencia de roles."""
    return require_roles(*roles)
