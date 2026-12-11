"""Tests de las funciones puras auxiliares del lanzador de escritorio."""

from pathlib import Path

import desktop_runner


def test_sqlite_url_es_absoluta_con_barras_normales() -> None:
    """La URL debe ser absoluta y válida en Windows y POSIX."""
    posix = desktop_runner._sqlite_url(Path("/root/proyecto/app.db"))
    assert posix == "sqlite:////root/proyecto/app.db"
    windows = desktop_runner._sqlite_url(Path("C:/Usuarios/app.db"))
    assert windows == "sqlite:///C:/Usuarios/app.db"