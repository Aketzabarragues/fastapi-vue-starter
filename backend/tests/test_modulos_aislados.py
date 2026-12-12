"""Tests de aislamiento de los módulos de la aplicación.

Usan `modulos.toml` (fuente de verdad) para comprobar que ningún módulo
importa de otro salvo los declarados en `depende_de`, y que fuera de
`backend/app/modules/` solo `main.py` importa del registro de módulos.
"""

import re
import tomllib
from pathlib import Path
from typing import cast

RAIZ = Path(__file__).resolve().parents[2]
DIRECTORIO_APP = RAIZ / "backend" / "app"
DIRECTORIO_MODULOS = DIRECTORIO_APP / "modules"


def _cargar_modulos() -> dict[str, dict[str, object]]:
    with open(RAIZ / "modulos.toml", "rb") as fichero:
        modulos: dict[str, dict[str, object]] = tomllib.load(fichero)["modulos"]
    return modulos


def _imports_modulos_en(texto: str) -> list[str]:
    """Nombres de módulos que el texto importa a través de `app.modules`."""
    nombres: list[str] = []
    patron_directo = re.compile(r"\b(?:from|import)\s+app\.modules\.(\w+)")
    nombres.extend(patron_directo.findall(texto))
    patron_paquete = re.compile(r"\bfrom\s+app\.modules\s+import\s+([^\n(]+)")
    for grupo in patron_paquete.findall(texto):
        nombres.extend(item.strip().split(" as ")[0].strip() for item in grupo.split(","))
    return nombres


def test_aislamiento_entre_modulos() -> None:
    """Un módulo solo importa de otros si figuran en su `depende_de`."""
    for nombre, definicion in _cargar_modulos().items():
        directorio = DIRECTORIO_MODULOS / str(nombre)
        assert directorio.is_dir(), f"El módulo '{nombre}' no existe en {directorio}"
        # "base" es la infraestructura común de todos los módulos, no un módulo.
        permitidos = {"base", str(nombre), *definicion["depende_de"]}  # type: ignore[misc]
        for fichero in directorio.rglob("*.py"):
            imports = _imports_modulos_en(fichero.read_text(encoding="utf-8"))
            ilegal = [otro for otro in imports if otro not in permitidos]
            assert not ilegal, (
                f"El módulo '{nombre}' importa de forma no declarada: {ilegal} "
                f"(en {fichero.relative_to(RAIZ)})"
            )


def test_rutas_declaradas_existen() -> None:
    """Toda ruta declarada en `rutas` del manifiesto existe en el repositorio."""
    for nombre, definicion in _cargar_modulos().items():
        for ruta in cast("list[str]", definicion["rutas"]):
            assert (RAIZ / ruta).exists(), (
                f"La ruta '{ruta}' declarada para el módulo '{nombre}' no existe"
            )


def test_solo_main_importa_modulos_fuera_del_registro() -> None:
    """Fuera de `app/modules/`, solo `main.py` puede importar del registro."""
    for fichero in DIRECTORIO_APP.rglob("*.py"):
        if DIRECTORIO_MODULOS in fichero.parents or fichero.name == "main.py":
            continue
        imports = _imports_modulos_en(fichero.read_text(encoding="utf-8"))
        assert not imports, (
            f"{fichero.relative_to(RAIZ)} importa de app.modules ({imports}); "
            "solo main.py y app/modules/__init__.py están permitidos"
        )