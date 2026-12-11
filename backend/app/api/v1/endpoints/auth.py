"""Endpoints de autenticación."""

import logging

import jwt
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response, status

from app.api.deps import CurrentUser, DbSession
from app.api.v1.endpoints._services import register_audit, send_email
from app.core.config import settings
from app.core.reset_tokens import consume_reset_token, create_reset_token
from app.core.security import (
    ACCESS_TOKEN_EXPIRES_SECONDS,
    check_rate_limit,
    clear_auth_cookies,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    register_failed_attempt,
    reset_rate_limit,
    set_auth_cookies,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
)
from app.schemas.user import UserOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    response: Response,
    db: DbSession,
    payload: LoginRequest,
    background_tasks: BackgroundTasks,
) -> TokenResponse:
    """Autentica al usuario y fija las cookies de sesión."""
    rate_key = f"{_client_ip(request)}:{payload.email}"
    allowed, retry_after = check_rate_limit(rate_key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Demasiados intentos. Reintenta en {retry_after} s.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        register_failed_attempt(rate_key)
        register_audit(
            db,
            user=None,
            action="login_failed",
            entity="user",
            detail=payload.email,
            ip_address=_client_ip(request),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo"
        )

    reset_rate_limit(rate_key)
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    set_auth_cookies(response, access_token, refresh_token)

    register_audit(
        db,
        user=user,
        action="login",
        entity="user",
        detail=user.email,
        ip_address=_client_ip(request),
    )
    db.commit()

    background_tasks.add_task(send_email, user.email, "Nuevo inicio de sesión", "")
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_EXPIRES_SECONDS,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: DbSession) -> TokenResponse:
    """Renueva el access token a partir del refresh token en cookie."""
    raw_refresh = request.cookies.get("refresh_token")
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token ausente"
        )
    try:
        payload = decode_token(raw_refresh, expected_type="refresh")
    except jwt.PyJWTError:
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido"
        ) from None

    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario no válido"
        )

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_EXPIRES_SECONDS,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(request: Request, response: Response, db: DbSession) -> MessageResponse:
    """Cierra la sesión eliminando las cookies."""
    register_audit(
        db,
        user=None,
        action="logout",
        entity="user",
        detail=_client_ip(request),
        ip_address=_client_ip(request),
    )
    db.commit()
    clear_auth_cookies(response)
    return MessageResponse(message="Sesión cerrada")


@router.get("/me", response_model=UserOut)
def read_me(current_user: CurrentUser) -> UserOut:
    """Devuelve el usuario autenticado."""
    return UserOut.model_validate(current_user)


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    request: Request, db: DbSession, payload: ForgotPasswordRequest
) -> MessageResponse:
    """Inicia el flujo de reseteo de contraseña.

    Siempre responde con el mismo mensaje para no revelar qué correos existen.
    """
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user is None:
        return MessageResponse(
            message="Si el correo está registrado, recibirás las instrucciones"
        )
    if not settings.ENABLE_EMAIL_FLOWS or not settings.SMTP_HOST:
        # Sin SMTP el token no se puede entregar: no se genera ninguno.
        logger.info("Flujo de email desactivado; no se genera token de reseteo")
        return MessageResponse(
            message="Si el correo está registrado, recibirás las instrucciones"
        )

    token = create_reset_token(db, user.id)
    register_audit(
        db,
        user=user,
        action="forgot_password",
        entity="user",
        detail=user.email,
        ip_address=_client_ip(request),
    )
    db.commit()

    await send_email(
        user.email,
        "Restablecer contraseña",
        f"Usa este enlace para restablecer tu contraseña: /reset-password?token={token}",
    )

    return MessageResponse(message="Si el correo está registrado, recibirás las instrucciones")


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    request: Request, db: DbSession, payload: ResetPasswordRequest
) -> MessageResponse:
    """Completa el reseteo de contraseña con un token de un solo uso."""
    user_id = consume_reset_token(db, payload.token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Token de reseteo inválido"
        )
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )
    user.hashed_password = hash_password(payload.new_password)
    register_audit(
        db,
        user=user,
        action="reset_password",
        entity="user",
        detail=user.email,
        ip_address=_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="Contraseña actualizada")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    request: Request, db: DbSession, payload: ChangePasswordRequest, current_user: CurrentUser
) -> MessageResponse:
    """Cambia la contraseña del usuario autenticado."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Contraseña actual incorrecta"
        )
    current_user.hashed_password = hash_password(payload.new_password)
    register_audit(
        db,
        user=current_user,
        action="change_password",
        entity="user",
        detail=current_user.email,
        ip_address=_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="Contraseña actualizada")
