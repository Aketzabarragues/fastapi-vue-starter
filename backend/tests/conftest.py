"""Fixtures compartidas: BD SQLite en memoria y cliente HTTP asíncrono."""

import os
from collections.abc import AsyncIterator, Iterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "clave-de-pruebas-suficientemente-larga")
os.environ.setdefault("ENVIRONMENT", "test")

# Importar el registro de módulos registra todos los modelos (incluidos los
# de los módulos) en `Base.metadata` antes de que `create_all` cree las tablas.
from app.db.base import Base
from app.modules import MODULOS

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin1234"
VIEWER_EMAIL = "viewer@example.com"
VIEWER_PASSWORD = "viewer1234"


@pytest.fixture
def engine():
    """Motor SQLite en memoria compartido entre conexiones."""
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=eng)
    yield eng
    Base.metadata.drop_all(bind=eng)
    eng.dispose()


@pytest.fixture
def session_factory(engine):
    """Sesiones adicionales sobre el motor compartido, sin re-sembrar usuarios."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def seed_users(session_factory) -> None:
    """Inserta los usuarios de prueba en la base de datos.

    Solo siembra si el módulo auth está registrado: en una variante de
    desmontaje sin auth no hay usuarios que insertar y los tests que dependan
    de ellos fallarán de forma visible.
    """
    if not any(_modulo.nombre == "auth" for _modulo in MODULOS):
        return
    from app.modules.auth.modelo import User
    from app.modules.auth.security import hash_password

    session = session_factory()
    session.add_all(
        [
            User(
                email=ADMIN_EMAIL,
                full_name="Admin Test",
                hashed_password=hash_password(ADMIN_PASSWORD),
                role="admin",
                is_active=True,
            ),
            User(
                email=VIEWER_EMAIL,
                full_name="Viewer Test",
                hashed_password=hash_password(VIEWER_PASSWORD),
                role="viewer",
                is_active=True,
            ),
        ]
    )
    session.commit()
    session.close()


@pytest.fixture
def db(engine) -> Iterator[Session]:
    """Sesión de BD con los usuarios de prueba."""
    testing = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = testing()
    seed_users(testing)
    yield session
    session.close()


@pytest.fixture
async def client(engine) -> AsyncIterator[AsyncClient]:
    """Cliente HTTP contra la aplicación con la BD de pruebas inyectada."""
    from app.db.session import get_db

    testing = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    seed_users(testing)

    def _get_db() -> Iterator[Session]:
        session = testing()
        try:
            yield session
        finally:
            session.close()

    from app.main import app

    app.dependency_overrides[get_db] = _get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()
