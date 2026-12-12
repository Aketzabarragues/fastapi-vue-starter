"""Tests del CRUD de usuarios y del control de acceso por roles."""

from httpx import AsyncClient

from tests.ayuda import _id_usuario, _login
from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD, VIEWER_EMAIL, VIEWER_PASSWORD


async def test_users_requires_admin(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users")
    assert response.status_code == 401


async def test_viewer_cannot_list_users(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": VIEWER_EMAIL, "password": VIEWER_PASSWORD}
    )
    response = await client.get("/api/v1/users")
    assert response.status_code == 403


async def test_admin_lists_users_paginated(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.get("/api/v1/users", params={"page": 1, "page_size": 10})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["page"] == 1
    assert len(body["items"]) == 2
    assert {u["email"] for u in body["items"]} == {ADMIN_EMAIL, VIEWER_EMAIL}


async def test_admin_search_filters_users(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.get("/api/v1/users", params={"search": "viewer"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["email"] == VIEWER_EMAIL


async def test_admin_creates_user(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.post(
        "/api/v1/users",
        json={
            "email": "nuevo@example.com",
            "full_name": "Nuevo",
            "password": "clave12345",
            "role": "editor",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "nuevo@example.com"
    assert body["role"] == "editor"
    assert body["is_active"] is True


async def test_admin_cannot_create_duplicate_email(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response = await client.post(
        "/api/v1/users",
        json={"email": VIEWER_EMAIL, "password": "clave12345", "role": "viewer"},
    )
    assert response.status_code == 409


async def test_admin_updates_and_deletes_user(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    created = await client.post(
        "/api/v1/users",
        json={"email": "borrable@example.com", "password": "clave12345", "role": "viewer"},
    )
    user_id = created.json()["id"]

    updated = await client.patch(
        f"/api/v1/users/{user_id}", json={"full_name": "Cambiado", "role": "editor"}
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Cambiado"
    assert updated.json()["role"] == "editor"

    deleted = await client.delete(f"/api/v1/users/{user_id}")
    assert deleted.status_code == 204

    missing = await client.get(f"/api/v1/users/{user_id}")
    assert missing.status_code == 404


async def test_admin_resets_password(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    users = await client.get("/api/v1/users", params={"search": "viewer"})
    user_id = users.json()["items"][0]["id"]

    response = await client.post(
        f"/api/v1/users/{user_id}/reset-password", json={"new_password": "reseteada123"}
    )
    assert response.status_code == 200

    await client.post("/api/v1/auth/logout")
    login = await client.post(
        "/api/v1/auth/login", json={"email": VIEWER_EMAIL, "password": "reseteada123"}
    )
    assert login.status_code == 200


async def test_admin_cannot_delete_own_account(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    me = await client.get("/api/v1/auth/me")
    response = await client.delete(f"/api/v1/users/{me.json()['id']}")
    assert response.status_code == 400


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
