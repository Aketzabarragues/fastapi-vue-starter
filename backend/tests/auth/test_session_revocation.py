"""Tests de revocación de sesiones mediante el claim `tv` del JWT."""

from collections.abc import Iterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.modules.auth.reset_tokens import create_reset_token
from app.modules.auth.security import _attempts
from tests.ayuda import _id_usuario, _login
from tests.conftest import VIEWER_EMAIL, VIEWER_PASSWORD


@pytest.fixture(autouse=True)
def limpiar_rate_limit() -> Iterator[None]:
    """El rate limit es global por proceso; aislar cada test."""
    _attempts.clear()
    yield
    _attempts.clear()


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


async def test_refresh_sin_cookie_no_consume_el_rate_limit(
    client: AsyncClient,
) -> None:
    """Una petición anónima (sin cookie) nunca cuenta como intento fallido."""
    for _ in range(settings.LOGIN_MAX_ATTEMPTS + 3):
        response = await client.post("/api/v1/auth/refresh")
        assert response.status_code == 401
        assert response.status_code != 429


async def test_refresh_valido_funciona_tras_peticiones_anonimas(
    client: AsyncClient,
) -> None:
    """Tras llenar el contador con peticiones anónimas, el refresh con cookie válida funciona."""
    from app.main import app

    await _login(client, VIEWER_EMAIL, VIEWER_PASSWORD)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as anonimo:
        for _ in range(settings.LOGIN_MAX_ATTEMPTS + 3):
            response = await anonimo.post("/api/v1/auth/refresh")
            assert response.status_code == 401

    # El mecanismo, no solo el síntoma: las peticiones anónimas no acumulan intentos.
    assert not any(k.startswith("refresh:") and v for k, v in _attempts.items())

    renovacion = await client.post("/api/v1/auth/refresh")
    assert renovacion.status_code == 200
    assert renovacion.json()["access_token"]
