"""Tests de las guardas de producción del objeto `Settings`."""

import pytest

from app.core.config import DEFAULT_FIRST_SUPERUSER_PASSWORD, DEFAULT_SECRET_KEY, Settings

SECRET_VALIDO = "clave-segura-distinta-de-las-pruebas"
PASSWORD_VALIDO = "password-segura-distinto"


def _produccion(**kwargs) -> Settings:
    """Configuración de producción válida salvo lo que el test sobrescriba."""
    valores = {
        "_env_file": None,
        "ENVIRONMENT": "production",
        "SECRET_KEY": SECRET_VALIDO,
        "FIRST_SUPERUSER_PASSWORD": PASSWORD_VALIDO,
        "AUTH_MODE": "jwt_cookie",
    }
    valores.update(kwargs)
    return Settings(**valores)


def test_produccion_rechaza_secret_key_por_defecto() -> None:
    with pytest.raises(ValueError, match="SECRET_KEY"):
        _produccion(SECRET_KEY=DEFAULT_SECRET_KEY)


def test_produccion_rechaza_password_por_defecto() -> None:
    with pytest.raises(ValueError, match="FIRST_SUPERUSER_PASSWORD"):
        _produccion(FIRST_SUPERUSER_PASSWORD=DEFAULT_FIRST_SUPERUSER_PASSWORD)


def test_produccion_rechaza_local_desktop() -> None:
    with pytest.raises(ValueError, match="local_desktop"):
        _produccion(AUTH_MODE="local_desktop")


def test_produccion_valida_no_lanza() -> None:
    settings = _produccion()
    assert settings.ENVIRONMENT == "production"


def test_desarrollo_con_valores_por_defecto_no_lanza() -> None:
    settings = Settings(
        _env_file=None,
        ENVIRONMENT="development",
        SECRET_KEY=DEFAULT_SECRET_KEY,
        FIRST_SUPERUSER_PASSWORD=DEFAULT_FIRST_SUPERUSER_PASSWORD,
        AUTH_MODE="local_desktop",
    )
    assert settings.SECRET_KEY == DEFAULT_SECRET_KEY