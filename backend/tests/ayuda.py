"""Helpers compartidos entre los tests de distintos módulos."""

from httpx import AsyncClient
from sqlalchemy.orm import Session

from app.modules.auth.modelo import User


def _id_usuario(session: Session, email: str) -> int:
    return session.query(User).filter(User.email == email).one().id


async def _login(client: AsyncClient, email: str, password: str) -> str:
    response = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]