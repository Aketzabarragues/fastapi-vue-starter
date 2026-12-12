"""Tests del modo `local_desktop`: solo accesible desde loopback."""

from collections.abc import Iterator

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy.orm import Session, sessionmaker
from starlette.requests import Request

from app.core.config import settings
from app.modules.auth.deps import LOCAL_DESKTOP_ALLOWED_HOSTS, get_current_user
from tests.conftest import seed_users


def _scope(client: tuple[str, int] | None) -> dict:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "path": "/api/v1/auth/me",
        "raw_path": b"/api/v1/auth/me",
        "query_string": b"",
        "root_path": "",
        "scheme": "http",
        "server": ("testserver", 80),
        "client": client,
        "headers": [(b"host", b"testserver")],
    }


@pytest.fixture
def cliente_local(monkeypatch, engine):
    """Cliente ASGI con AUTH_MODE=local_desktop y BD de pruebas inyectada."""
    from app.db.session import get_db
    from app.main import app

    monkeypatch.setattr(settings, "AUTH_MODE", "local_desktop")

    testing = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    seed_users(testing)

    def _get_db() -> Iterator[Session]:
        session = testing()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _get_db
    yield app
    app.dependency_overrides.clear()


async def test_host_no_loopback_recibe_403(cliente_local) -> None:
    transport = ASGITransport(app=cliente_local, client=("10.0.0.5", 1234))
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        response = await ac.get("/api/v1/auth/me")
    assert response.status_code == 403
    assert response.json()["detail"] == "Modo local solo accesible desde esta máquina"


async def test_host_loopback_pasa_el_filtro(cliente_local) -> None:
    transport = ASGITransport(app=cliente_local, client=("127.0.0.1", 1234))
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        response = await ac.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["email"] == "admin@example.com"


def test_cliente_ausente_recibe_403(cliente_local, engine) -> None:
    testing = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = testing()
    try:
        request = Request(_scope(client=None))
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(request=request, db=session, token=None)
        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == "Modo local solo accesible desde esta máquina"
    finally:
        session.close()


def test_constante_loopback_incluye_formas_equivalentes() -> None:
    assert {"127.0.0.1", "::1", "::ffff:127.0.0.1"} <= LOCAL_DESKTOP_ALLOWED_HOSTS