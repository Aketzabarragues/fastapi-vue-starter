"""Lanzador de escritorio para empaquetado portable con PyInstaller.

Antes de importar `app.*` fija el entorno (`DATABASE_URL`, `AUTH_MODE`,
`SECRET_KEY`): `app.core.config` congela `settings` en import-time con
`@lru_cache`, por lo que cualquier ajuste posterior llega tarde.
"""

import argparse
import os
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PUERTO_INICIAL = 8000
MAX_INTENTOS_PUERTO = 20
TIMEOUT_SALUD_S = 30.0


def _base_dir() -> Path:
    """Directorio de datos: junto al ejecutable si está congelado, raíz del repo en desarrollo."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _sqlite_url(db_path: Path) -> str:
    """URL SQLite absoluta con barras normales (válida en Windows y POSIX).

    `as_posix()` produce `C:/...` en Windows y `/...` en POSIX; ambos formatos
    los aceptan SQLAlchemy y el parseo de `session.py`.
    """
    return f"sqlite:///{db_path.as_posix()}"


def _load_or_create_secret(key_file: Path) -> str:
    """Lee la clave del fichero o genera una nueva y la persiste (permisos 0600 en POSIX)."""
    if key_file.exists():
        key = key_file.read_text(encoding="utf-8").strip()
        if key:
            return key
    key = secrets.token_urlsafe(48)
    key_file.write_text(key, encoding="utf-8")
    if os.name == "posix":
        key_file.chmod(0o600)
    return key


def _configure_env(base_dir: Path) -> None:
    """Fija las variables de entorno necesarias antes de importar `app.*`."""
    env_file = base_dir / ".env"
    if env_file.exists():
        # `env_file=".env"` en config.py se resuelve relativo al CWD;
        # con el chdir, el .env junto al ejecutable sí se lee.
        os.chdir(base_dir)
    else:
        os.environ.setdefault("AUTH_MODE", "local_desktop")
        os.environ.setdefault("DATABASE_URL", _sqlite_url(base_dir / "app.db"))
    if "SECRET_KEY" not in os.environ:
        os.environ["SECRET_KEY"] = _load_or_create_secret(base_dir / ".secret_key")


def _find_free_port(start: int = PUERTO_INICIAL, intentos: int = MAX_INTENTOS_PUERTO) -> int:
    """Primer puerto libre desde `start`, probando el bind con SO_REUSEADDR."""
    for offset in range(intentos):
        puerto = start + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((HOST, puerto))
            except OSError:
                continue
            return puerto
    raise RuntimeError(f"No hay puerto libre entre {start} y {start + intentos - 1}")


def _wait_for_health(puerto: int, timeout_s: float = TIMEOUT_SALUD_S) -> None:
    """Espera a que `/api/v1/health` responda 200 o agota el timeout."""
    url = f"http://{HOST}:{puerto}/api/v1/health"
    limite = time.monotonic() + timeout_s
    while time.monotonic() < limite:
        try:
            with urllib.request.urlopen(url, timeout=1) as respuesta:
                if respuesta.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            time.sleep(0.2)
    raise TimeoutError(f"`{url}` no respondió en {timeout_s:.0f} s")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Lanzador de escritorio de FastAPI Vue Starter")
    parser.add_argument(
        "--no-browser", action="store_true", help="no abrir el navegador al arrancar"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help=f"fuerza el puerto (por defecto, el libre desde {PUERTO_INICIAL})",
    )
    args = parser.parse_args(argv)

    _configure_env(_base_dir())

    puerto = args.port if args.port is not None else _find_free_port()

    # Import diferido: el entorno ya debe estar fijado (Settings se congelan en import-time).
    import uvicorn

    from app.main import app

    config = uvicorn.Config(app, host=HOST, port=puerto, log_level="info")
    server = uvicorn.Server(config)
    hilo = threading.Thread(target=server.run, name="uvicorn", daemon=True)
    hilo.start()

    try:
        _wait_for_health(puerto)
    except OSError as exc:
        print(f"Error: el servidor no arrancó: {exc}", file=sys.stderr)
        server.should_exit = True
        hilo.join(timeout=5)
        sys.exit(1)

    print(f"Sirviendo en http://{HOST}:{puerto}")
    if not args.no_browser:
        webbrowser.open(f"http://{HOST}:{puerto}")

    try:
        hilo.join()
    except KeyboardInterrupt:
        server.should_exit = True
        hilo.join()


if __name__ == "__main__":
    main()