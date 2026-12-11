"""Tests de autenticación: login, cookies, refresh y cambio de contraseña."""

from httpx import AsyncClient

from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, VIEWER_EMAIL, VIEWER_PASSWORD


async def test_login_sets_httponly_cookies(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900

    set_cookie = response.headers.get("set-cookie", "")
    assert "access_token=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie.lower().replace("samesite=lax", "SameSite=lax")

    cookies = response.cookies
    assert "access_token" in cookies
    assert "refresh_token" in cookies


async def test_login_invalid_credentials(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": "incorrecta"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Credenciales incorrectas"


async def test_me_requires_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


async def test_me_returns_current_user(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["email"] == ADMIN_EMAIL
    assert response.json()["role"] == "admin"


async def test_refresh_renews_tokens(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.post("/api/v1/auth/refresh")
    assert response.status_code == 200
    assert "access_token" in response.json()


async def test_refresh_without_cookie_fails(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/refresh")
    assert response.status_code == 401


async def test_logout_clears_cookies(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    assert response.json()["message"] == "Sesión cerrada"

    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 401


async def test_change_password_flow(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": VIEWER_EMAIL, "password": VIEWER_PASSWORD}
    )
    bad = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "malaclave", "new_password": "nuevaclave123"},
    )
    assert bad.status_code == 400

    good = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": VIEWER_PASSWORD, "new_password": "nuevaclave123"},
    )
    assert good.status_code == 200


async def test_forgot_password_does_not_leak_existence(client: AsyncClient) -> None:
    existing = await client.post("/api/v1/auth/forgot-password", json={"email": ADMIN_EMAIL})
    missing = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "nadie@example.com"}
    )
    assert existing.status_code == missing.status_code == 200
    assert existing.json()["message"] == missing.json()["message"]
