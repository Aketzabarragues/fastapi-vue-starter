"""Tests del listado de auditoría."""

from httpx import AsyncClient

from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, VIEWER_EMAIL, VIEWER_PASSWORD


async def test_audit_requires_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/v1/audit")
    assert response.status_code == 401


async def test_viewer_cannot_read_audit(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": VIEWER_EMAIL, "password": VIEWER_PASSWORD}
    )
    response = await client.get("/api/v1/audit")
    assert response.status_code == 403


async def test_admin_reads_audit_after_login(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.get("/api/v1/audit")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert body["items"][0]["action"] == "login"
    assert body["items"][0]["user_email"] == ADMIN_EMAIL


async def test_audit_filters_by_action(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    await client.post("/api/v1/auth/logout")
    # El logout limpia las cookies: hay que volver a autenticarse para leer la auditoría.
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )

    response = await client.get("/api/v1/audit", params={"action": "logout"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["action"] == "logout"
