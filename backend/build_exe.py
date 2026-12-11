"""Construye el ejecutable portable del backend con PyInstaller.

Uso: `uv run python build_exe.py` (o `python build_exe.py`) desde `backend/`.
El binario queda en `backend/dist/fastapi-vue-starter` (`.exe` en Windows).
`--dry-run` imprime los args de PyInstaller sin lanzar la compilación.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"
STATIC_DIR = BACKEND_DIR / "static"
DIST_DIR = BACKEND_DIR / "dist"
ENTRY_SCRIPT = BACKEND_DIR / "desktop_runner.py"
NOMBRE_EJE = "fastapi-vue-starter"

# uvicorn importa loops, protocolos y lifespan por string dinámico (import_string):
# el análisis estático de PyInstaller no los detecta. pwdlib/argon2 se recogen por
# import dinámico del backend de hashing; el resto es uso implícito en runtime.
HIDDEN_IMPORTS = [
    "uvicorn",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "pwdlib",
    "argon2",
    "sqlalchemy.dialects.sqlite",
    "pydantic",
    "aiosmtplib",
    "email_validator",
    "python_multipart",
]


def _asegurar_spa() -> None:
    """Compila la SPA en `frontend/` si falta `backend/static/index.html`."""
    if (STATIC_DIR / "index.html").exists():
        return
    print("SPA no compilada: ejecutando `npm run build` en frontend/ ...")
    try:
        subprocess.run(["npm", "run", "build"], cwd=FRONTEND_DIR, check=True)
    except FileNotFoundError:
        sys.exit("Error: `npm` no está disponible. Instala Node.js y reintenta.")
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Error: `npm run build` falló (código {exc.returncode}).")
    if not (STATIC_DIR / "index.html").exists():
        sys.exit("Error: el build de la SPA no generó backend/static/index.html.")


def _argumentos_pyinstaller(spec_dir: Path) -> list[str]:
    """Args de PyInstaller.

    El destino dentro del bundle debe ser `static`: `_static_dir()` en
    `app/main.py` busca `sys._MEIPASS/static`. `os.pathsep` es `:` en
    Linux/macOS y `;` en Windows.
    """
    args = [
        "--onefile",
        "--name",
        NOMBRE_EJE,
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(spec_dir / "work"),
        "--specpath",
        str(spec_dir),
        "--noconfirm",
        f"--add-data={STATIC_DIR}{os.pathsep}static",
    ]
    args += [f"--hidden-import={modulo}" for modulo in HIDDEN_IMPORTS]
    args.append(str(ENTRY_SCRIPT))
    return args


def _limpiar_restos() -> None:
    """Borra workpath y spec de construcciones previas."""
    shutil.rmtree(BACKEND_DIR / "build", ignore_errors=True)
    for spec in BACKEND_DIR.glob("*.spec"):
        spec.unlink(missing_ok=True)


def main() -> None:
    try:
        from PyInstaller import __main__ as pyinstaller_main
    except ImportError:
        sys.exit("Error: PyInstaller no está instalado. Ejecuta `uv sync --extra dev`.")

    _asegurar_spa()

    with tempfile.TemporaryDirectory(prefix="pyinstaller_") as tmp:
        spec_dir = Path(tmp)
        args = _argumentos_pyinstaller(spec_dir)
        if "--dry-run" in sys.argv:
            print("PyInstaller args:")
            for arg in args:
                print(f"  {arg}")
            return
        _limpiar_restos()
        pyinstaller_main.run(args)

    candidatos = [DIST_DIR / NOMBRE_EJE, DIST_DIR / f"{NOMBRE_EJE}.exe"]
    generados = [ruta for ruta in candidatos if ruta.exists()]
    if not generados:
        sys.exit("Error: PyInstaller no generó el ejecutable esperado en dist/.")
    for ruta in generados:
        print(f"Ejecutable generado: {ruta}")


if __name__ == "__main__":
    main()