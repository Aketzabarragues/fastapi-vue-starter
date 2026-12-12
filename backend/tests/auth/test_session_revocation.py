"""Tests de revocación de sesiones mediante el claim `tv` del JWT."""

from collections.abc import Iterator

import pytest
from httpx import AsyncClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.modules.auth.modelo import User
from app.modules.auth.reset_tokens import create_reset_token
from app.modules.auth.security import _attempts
from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, VIEWER_EMAIL, VIEWER_PASSWORD


@pytest.fixture(autouse=True)
def limpiar_rate_limit() -> Iterator[None]:
    """El rate limit es global por proceso; aislar cada test."""
    _attempts.clear()
    yield
    _attempts.clear()


@pytest.fixture
def session_factory(engine):
    """Sesiones adicionales sobre el motor compartido, sin re-sembrar usuarios."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _id_usuario(session: Session, email: str) -> int:
    return session.query(User).filter(User.email == email).one().id


async def _login(client: AsyncClient, email: str, password: str) -> str:
    response = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


async def test_refresh_tras_logout_devuelve_401(client: AsyncClient) -> None:
    """Logout revoca la sesión: el refresh token repetido debe fallar."""
    login = await client.post(
        "/api/v1/auth/login", json={"email": VIEWER_EMAIL, "password": VIEWER_PASSWORD}
    )
    refresh_token = login.json()["refresh_token"]

    logout = await client.post("/api/v1/auth/logout")
    assert logout.status_code == 200

    response = await client.post(
        "/api/v1/auth/refresh", cookies={"refresh_token": refresh_token}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Sesión revocada"


async def test_change_password_revoca_token_anterior_pero_mantiene_sesion(
    client: AsyncClient,
) -> None:
    """change-password incrementa `tv` y reemite cookies: el token viejo falla."""
    viejo = await _login(client, VIEWER_EMAIL, VIEWER_PASSWORD)

    cambio = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": VIEWER_PASSWORD, "new_password": "nuevaclave123"},
    )
    assert cambio.status_code == 200

    con_token_viejo = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {viejo}"}
    )
    assert con_token_viejo.status_code == 401
    assert con_token_viejo.json()["detail"] == "Sesión revocada"

    con_cookies_nuevas = await client.get("/api/v1/auth/me")
    assert con_cookies_nuevas.status_code == 200
    assert con_cookies_nuevas.json()["email"] == VIEWER_EMAIL


async def test_reset_password_revoca_sesiones(
    client: AsyncClient, session_factory
) -> None:
    """El reseteo de contraseña (flujo email) invalida los tokens activos."""
    viejo = await _login(client, VIEWER_EMAIL, VIEWER_PASSWORD)

    session = session_factory()
    token = create_reset_token(session, _id_usuario(session, VIEWER_EMAIL))
    session.commit()
    session.close()

    response = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "otraclave123"},
    )
    assert response.status_code == 200

    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {viejo}"})
    assert me.status_code == 401
    assert me.json()["detail"] == "Sesión revocada"


async def test_refresh_satura_rate_limit(client: AsyncClient) -> None:
    """Tras `LOGIN_MAX_ATTEMPTS` fallos, refresh responde 429 con Retry-After."""
    invalido = "token.invalido"
    for _ in range(settings.LOGIN_MAX_ATTEMPTS):
        response = await client.post(
            "/api/v1/auth/refresh", cookies={"refresh_token": invalido}
        )
        assert response.status_code == 401

    bloqueado = await client.post(
        "/api/v1/auth/refresh", cookies={"refresh_token": invalido}
    )
    assert bloqueado.status_code == 429
    assert bloqueado.headers.get("retry-after")


async def test_admin_reset_password_revoca_sesion_del_objetivo(
    client: AsyncClient, session_factory
) -> None:
    """El reseteo administrativo invalida la sesión del usuario objetivo."""
    await _login(client, ADMIN_EMAIL, ADMIN_PASSWORD)
    token_viewer = await _login(client, VIEWER_EMAIL, VIEWER_PASSWORD)
    # Restaurar las cookies de admin tras el login del viewer.
    await _login(client, ADMIN_EMAIL, ADMIN_PASSWORD)

    session = session_factory()
    viewer_id = _id_usuario(session, VIEWER_EMAIL)
    session.close()

    response = await client.post(
        f"/api/v1/users/{viewer_id}/reset-password",
        json={"new_password": "nuevaclave123"},
    )
    assert response.status_code == 200

    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_viewer}"})
    assert me.status_code == 401
    assert me.json()["detail"] == "Sesión revocada"