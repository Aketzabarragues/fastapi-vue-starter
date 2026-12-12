"""Tests de los tokens de reseteo de contraseña persistidos."""

import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import app.modules.auth.router as auth_endpoint
from app.core.config import settings
from app.modules.auth.modelo import User
from app.modules.auth.modelo_reset import PasswordResetToken
from app.modules.auth.reset_tokens import consume_reset_token, create_reset_token
from tests.conftest import ADMIN_EMAIL

MENSAJE_GENERICO = "Si el correo está registrado, recibirás las instrucciones"


def _a_utc(valor: datetime) -> datetime:
    """Normaliza un datetime a UTC; SQLite devuelve valores naive."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=UTC)
    return valor.astimezone(UTC)


def _id_admin(db: Session) -> int:
    return db.query(User).filter(User.email == ADMIN_EMAIL).one().id


def test_token_se_usa_una_sola_vez(db: Session) -> None:
    user_id = _id_admin(db)
    token = create_reset_token(db, user_id)
    assert consume_reset_token(db, token) == user_id
    assert consume_reset_token(db, token) is None


def test_token_caducado_no_es_valido(db: Session) -> None:
    user_id = _id_admin(db)
    token = create_reset_token(db, user_id)
    registro = db.query(PasswordResetToken).filter_by(user_id=user_id).one()
    registro.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    assert consume_reset_token(db, token) is None


def test_token_inexistente_devuelve_none(db: Session) -> None:
    assert consume_reset_token(db, "token-que-no-existe") is None


def test_en_bd_solo_va_el_hash(db: Session) -> None:
    user_id = _id_admin(db)
    token = create_reset_token(db, user_id)
    registro = db.query(PasswordResetToken).filter_by(user_id=user_id).one()
    assert registro.token_hash != token
    assert registro.token_hash == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert len(registro.token_hash) == 64


def test_segundo_token_invalida_el_primero(db: Session) -> None:
    user_id = _id_admin(db)
    token1 = create_reset_token(db, user_id)
    token2 = create_reset_token(db, user_id)
    assert consume_reset_token(db, token1) is None
    assert consume_reset_token(db, token2) == user_id


def test_caducidad_segun_setting(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "RESET_TOKEN_EXPIRE_MINUTES", 5)
    user_id = _id_admin(db)
    antes = datetime.now(UTC)
    create_reset_token(db, user_id)
    registro = db.query(PasswordResetToken).filter_by(user_id=user_id).one()
    expira = _a_utc(registro.expires_at)
    assert timedelta(minutes=4, seconds=50) < expira - antes < timedelta(minutes=6)


async def test_forgot_password_sin_smtp_no_crea_nada(
    client: AsyncClient, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "ENABLE_EMAIL_FLOWS", False)
    monkeypatch.setattr(settings, "SMTP_HOST", None)
    respuesta = await client.post("/api/v1/auth/forgot-password", json={"email": ADMIN_EMAIL})
    assert respuesta.status_code == 200
    assert respuesta.json()["message"] == MENSAJE_GENERICO
    with Session(engine) as sesion:
        assert sesion.scalar(select(func.count()).select_from(PasswordResetToken)) == 0


async def test_forgot_password_con_smtp_crea_token(
    client: AsyncClient, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "ENABLE_EMAIL_FLOWS", True)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.invalid")
    cuerpos: list[str] = []

    async def _falso_envio(to: str, subject: str, body: str) -> bool:
        cuerpos.append(body)
        return True

    monkeypatch.setattr(auth_endpoint, "send_email", _falso_envio)
    respuesta = await client.post("/api/v1/auth/forgot-password", json={"email": ADMIN_EMAIL})
    assert respuesta.status_code == 200
    assert respuesta.json()["message"] == MENSAJE_GENERICO
    assert len(cuerpos) == 1
    with Session(engine) as sesion:
        registro = sesion.scalar(select(PasswordResetToken))
        assert registro is not None
        token_enviado = cuerpos[0].split("token=")[1]
        assert registro.token_hash != token_enviado
        assert registro.token_hash == hashlib.sha256(token_enviado.encode("utf-8")).hexdigest()