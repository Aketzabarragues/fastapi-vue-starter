#!/usr/bin/env python3
"""Verifica que la aplicación funciona tras quitar módulos.

Copia los ficheros versionados del repositorio a un directorio temporal
fuera del repo, elimina los módulos indicados (sus rutas, sus líneas de
registro y sus secciones del manifiesto `modulos.toml`) y ejecuta en la
copia: `ruff check`, `pytest`, `npm run type-check` y `npm run build`.
Si tras quitar módulos quedan modelos en `Base.metadata`, borra
`alembic/versions/*.py` y regenera la migración inicial con
`alembic revision --autogenerate`.

Uso:
    python scripts/verificar_variantes.py --sin audit users
    python scripts/verificar_variantes.py --sin audit users auth
    python scripts/verificar_variantes.py --sin audit --sin-frontend

Las comprobaciones usan el intérprete y las herramientas del venv del repo
(`backend/.venv`, creado con `make install-backend`); el script no lo crea
automáticamente: si falta, avisa y termina con error. El repo solo se lee:
todo lo que se modifica o genera ocurre en la copia temporal. Al terminar la
copia se elimina; si algo falla se conserva e imprime su ruta para depurar.

Al quitar el módulo `auth` del frontend, el registro define una reserva de
`useSesion` con valores neutros: `DashboardView.vue` y `AppShell.vue` la
consumen y sin ella la variante no compilaría. La copia es un artefacto
desechable, por eso el stub es aceptable.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
VENV = REPO / "backend" / ".venv"
PYTHON_VENV = VENV / "bin" / "python"
RUFF = VENV / "bin" / "ruff"
ALEMBIC = VENV / "bin" / "alembic"
MANIFIESTO = REPO / "modulos.toml"
REGISTRO_BACKEND = REPO / "backend" / "app" / "modules" / "__init__.py"
REGISTRO_FRONTEND = REPO / "frontend" / "src" / "modules" / "index.ts"

# Reserva de `useSesion` para variantes sin el módulo auth del frontend.
STUB_SESION = """
// Variante de prueba: el módulo auth se ha quitado y `useSesion` ya no
// existe. Se define una reserva con valores neutros para que las vistas base
// (Dashboard, AppShell) sigan compilando; la copia es un artefacto desechable.
export function useSesion() {
  return {
    isAdmin: computed(() => false),
    role: computed<UserRole>(() => 'viewer'),
  }
}
"""
STUB_IMPORTS = """import { computed } from 'vue'

import type { UserRole } from '@/lib/types'
"""


class FalloVariante(Exception):
    """Algo falló en la copia temporal; la variante no es válida."""


def _aviso_git() -> None:
    """Avisa si el repo tiene cambios sin commitear (no aborta).

    `git ls-files` solo copia ficheros versionados: los cambios sin
    commitear no llegan a la copia. Los documentos y este script tampoco,
    pero no afectan a las comprobaciones.
    """
    resultado = subprocess.run(
        ["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True, check=True
    )
    if resultado.stdout.strip():
        print(
            "AVISO: el repositorio tiene cambios sin commitear; "
            "la copia solo incluye ficheros versionados."
        )


def _copiar_versionados(copia: Path) -> None:
    """Copia a `copia` los ficheros versionados (`git ls-files`)."""
    listado = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True
    ).stdout
    ficheros = [Path(ruta) for ruta in listado.decode().split("\0") if ruta]
    for relativo in ficheros:
        destino = copia / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / relativo, destino)
    print(f"Copiados {len(ficheros)} ficheros versionados a {copia}")


def _enlazar_node_modules(copia: Path) -> None:
    """Enlaza `node_modules` del repo en la copia; si no, los copia."""
    original = REPO / "frontend" / "node_modules"
    destino = copia / "frontend" / "node_modules"
    if not original.is_dir():
        raise FalloVariante(
            "No existe frontend/node_modules en el repo; ejecuta `make install-frontend`."
        )
    try:
        destino.symlink_to(original, target_is_directory=True)
        print("node_modules enlazado (symlink) en la copia.")
    except OSError:
        print("Symlink imposible; copiando node_modules (puede tardar)...")
        shutil.copytree(original, destino, symlinks=True)
        print("node_modules copiado en la copia.")


def _cargar_manifiesto(ruta: Path) -> dict[str, dict]:
    """Lee el manifiesto `modulos.toml`."""
    with open(ruta, "rb") as fichero:
        return dict(tomllib.load(fichero)["modulos"])


def _validar_dependencias(modulos: dict[str, dict], quitados: list[str]) -> None:
    """Rechaza quitar un módulo del que dependa otro que se mantiene."""
    mantiene = set(modulos) - set(quitados)
    problema: dict[str, list[str]] = {}
    for nombre in quitados:
        dependientes = sorted(
            otro for otro in mantiene if nombre in modulos[otro]["depende_de"]
        )
        if dependientes:
            problema[nombre] = dependientes
    if problema:
        partes = [
            f"no se puede quitar '{nombre}': {', '.join(dependientes)} "
            f"depend{'e' if len(dependientes) == 1 else 'en'} de él"
            for nombre, dependientes in problema.items()
        ]
        raise FalloVariante("; ".join(partes) + ".")


def _borrar_rutas(copia: Path, rutas: list[str]) -> None:
    """Borra en la copia las rutas indicadas del manifiesto."""
    for ruta in rutas:
        objetivo = copia / ruta
        if objetivo.is_dir():
            shutil.rmtree(objetivo)
        elif objetivo.exists():
            objetivo.unlink()


def _quitar_seccion_manifiesto(texto: str, nombre: str) -> str:
    """Elimina del texto la sección `[modulos.<nombre>]` y su contenido."""
    lineas = texto.splitlines(keepends=True)
    resultado: list[str] = []
    dentro = False
    encabezado = f"[modulos.{nombre}]"
    for linea in lineas:
        if linea.startswith("["):
            dentro = linea.strip() == encabezado
        if not dentro:
            resultado.append(linea)
    # Compacta las líneas en blanco dobles que deja la sección borrada.
    compactado = re.sub(r"\n{3,}", "\n\n", "".join(resultado))
    return compactado


def _editar_registro_backend(copia: Path, quitados: list[str]) -> None:
    """Quita del registro del backend las líneas y nombres de los módulos."""
    ruta = copia / REGISTRO_BACKEND.relative_to(REPO)
    lineas = ruta.read_text(encoding="utf-8").splitlines(keepends=True)
    resultado: list[str] = []
    for linea in lineas:
        if any(f"# modulo:{nombre}" in linea for nombre in quitados):
            continue
        coincidencia = re.match(r"^from app\.modules import (.+)\n$", linea)
        if coincidencia:
            nombres = [item.strip() for item in coincidencia.group(1).split(",")]
            mantenidos = [nombre for nombre in nombres if nombre not in quitados]
            if mantenidos:
                resultado.append("from app.modules import " + ", ".join(mantenidos) + "\n")
            continue
        resultado.append(linea)
    ruta.write_text("".join(resultado), encoding="utf-8")


def _editar_registro_frontend(copia: Path, quitados: list[str]) -> None:
    """Quita del registro del frontend imports, exports y líneas de marcador."""
    ruta = copia / REGISTRO_FRONTEND.relative_to(REPO)
    lineas = ruta.read_text(encoding="utf-8").splitlines(keepends=True)
    resultado: list[str] = []
    for linea in lineas:
        if any(f"// modulo:{nombre}" in linea for nombre in quitados):
            continue
        if any(
            re.search(rf"from '@/modules/{nombre}(/|')", linea) for nombre in quitados
        ):
            continue
        resultado.append(linea)
    texto = "".join(resultado)
    if "auth" in quitados:
        # Las vistas base consumen `useSesion`; sin auth no existe.
        texto = texto.replace(
            "import type { ModuloFrontend } from '@/modules/base'",
            STUB_IMPORTS + "\nimport type { ModuloFrontend } from '@/modules/base'",
        )
        texto = texto.rstrip("\n") + "\n" + STUB_SESION
    ruta.write_text(texto, encoding="utf-8")


def _ejecutar(paso: str, comando: list[str], cwd: Path) -> None:
    """Ejecuta un comando en `cwd`; si falla, termina la variante."""
    print(f"\n=== {paso} ===")
    proceso = subprocess.run(comando, cwd=cwd)
    if proceso.returncode != 0:
        raise FalloVariante(f"Fallo en: {paso} (código {proceso.returncode})")


def _tablas_metadata(copia_backend: Path) -> list[str]:
    """Devuelve las tablas de `Base.metadata` importando la app en la copia."""
    codigo = (
        "import app.modules  # noqa: F401  (registra los modelos)\n"
        "from app.db.base import Base\n"
        "print(*sorted(Base.metadata.tables))\n"
    )
    proceso = subprocess.run(
        [str(PYTHON_VENV), "-c", codigo],
        cwd=copia_backend,
        capture_output=True,
        text=True,
    )
    if proceso.returncode != 0:
        raise FalloVariante(
            "No se pudo importar la app en la copia:\n" + proceso.stderr.strip()
        )
    return proceso.stdout.split()


def _regenerar_alembic(copia: Path, tablas: list[str]) -> None:
    """Regenera la migración inicial si quedan modelos; si no, la omite."""
    backend = copia / "backend"
    if not tablas:
        print("\n=== Alembic ===")
        print("No quedan modelos tras quitar los módulos: Alembic omitido.")
        return
    versions = backend / "alembic" / "versions"
    for fichero in versions.glob("*.py"):
        fichero.unlink()
    print(f"\n=== Alembic ===\nQuedan modelos ({', '.join(tablas)}):")
    print("borrando alembic/versions/*.py y regenerando la migración inicial...")
    _ejecutar(
        "alembic revision --autogenerate",
        [str(ALEMBIC), "revision", "--autogenerate", "-m", "migracion-inicial"],
        backend,
    )


def _parchear_cache_vite(copia: Path) -> None:
    """Redirige la caché de Vite dentro de la copia para no tocar el repo."""
    ruta = copia / "frontend" / "vite.config.ts"
    texto = ruta.read_text(encoding="utf-8")
    parche = "  cacheDir: path.resolve(rootDir, '.vite-cache'),\n  build: {"
    if "  build: {" in texto and ".vite-cache" not in texto:
        ruta.write_text(texto.replace("  build: {", parche, 1), encoding="utf-8")


def _main(argv: list[str] | None = None) -> int:
    # La salida del script y la de los subprocesos debe interlebar en orden.
    sys.stdout.reconfigure(line_buffering=True)
    parser = argparse.ArgumentParser(
        description="Verifica que la app funciona tras quitar módulos."
    )
    parser.add_argument(
        "--sin",
        nargs="+",
        action="append",
        default=[],
        metavar="MODULO",
        help="módulos a quitar (se pueden repetir la opción)",
    )
    parser.add_argument(
        "--sin-frontend",
        action="store_true",
        help="no ejecuta type-check ni build del frontend",
    )
    argumentos = parser.parse_args(argv)
    quitados = sorted({nombre for grupo in argumentos.sin for nombre in grupo})

    if not PYTHON_VENV.exists():
        print(
            "Error: no existe backend/.venv. Ejecuta `make install-backend` "
            "antes de verificar variantes.",
            file=sys.stderr,
        )
        return 2

    modulos = _cargar_manifiesto(MANIFIESTO)
    desconocidos = [nombre for nombre in quitados if nombre not in modulos]
    if desconocidos:
        disponibles = ", ".join(sorted(modulos))
        print(
            f"Error: módulos desconocidos: {desconocidos}. Disponibles: {disponibles}.",
            file=sys.stderr,
        )
        return 2
    try:
        _validar_dependencias(modulos, quitados)
    except FalloVariante as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    copia = Path(tempfile.mkdtemp(prefix="variantes-"))
    print(f"Variante: {' + '.join(quitados) if quitados else 'completa'}")
    print(f"Copia temporal: {copia}")
    try:
        _aviso_git()
        _copiar_versionados(copia)
        if not argumentos.sin_frontend:
            _enlazar_node_modules(copia)

        # Quita los módulos de la copia: rutas, manifiesto y registros.
        for nombre in quitados:
            _borrar_rutas(copia, modulos[nombre]["rutas"])
            # El manifiesto solo lista rutas de backend; el módulo frontend
            # vive en su propio directorio con el mismo nombre.
            shutil.rmtree(copia / "frontend" / "src" / "modules" / nombre, ignore_errors=True)
        if "auth" in quitados:
            # `tests/ayuda.py` siembra y autentica usuarios: solo lo consumen
            # tests de auth/users, y auth no puede quitarse sin ellos.
            ayuda = copia / "backend" / "tests" / "ayuda.py"
            ayuda.unlink(missing_ok=True)
        ruta_manifiesto = copia / "modulos.toml"
        texto = ruta_manifiesto.read_text(encoding="utf-8")
        for nombre in quitados:
            texto = _quitar_seccion_manifiesto(texto, nombre)
        ruta_manifiesto.write_text(texto, encoding="utf-8")
        _editar_registro_backend(copia, quitados)
        _editar_registro_frontend(copia, quitados)

        backend = copia / "backend"
        _ejecutar("ruff check (backend)", [str(RUFF), "check", "."], backend)
        _ejecutar("pytest (backend)", [str(PYTHON_VENV), "-m", "pytest"], backend)
        if not argumentos.sin_frontend:
            frontend = copia / "frontend"
            _parchear_cache_vite(copia)
            _ejecutar("npm run type-check (frontend)", ["npm", "run", "type-check"], frontend)
            _ejecutar("npm run build (frontend)", ["npm", "run", "build"], frontend)
        _regenerar_alembic(copia, _tablas_metadata(backend))
    except FalloVariante as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        print(f"La copia temporal se conserva para depurar: {copia}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as error:
        print(f"\nERROR de git: {error}", file=sys.stderr)
        print(f"La copia temporal se conserva para depurar: {copia}", file=sys.stderr)
        return 1

    shutil.rmtree(copia, ignore_errors=True)
    print("\nCopia temporal eliminada. Variante verificada correctamente.")
    return 0


if __name__ == "__main__":
    sys.exit(_main())