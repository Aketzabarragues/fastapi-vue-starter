"""Tests de aislamiento de los módulos de la aplicación.

Usan `modulos.toml` (fuente de verdad) para comprobar que ningún módulo
importa de otro salvo los declarados en `depende_de`, y que fuera de
`backend/app/modules/` solo `main.py` importa del registro de módulos.
La detección se hace sobre el AST de Python, no sobre el texto del fichero.
"""

import ast
import tomllib
from pathlib import Path
from typing import cast

RAIZ = Path(__file__).resolve().parents[2]
DIRECTORIO_APP = RAIZ / "backend" / "app"
DIRECTORIO_MODULOS = DIRECTORIO_APP / "modules"
PAQUETE_RAIZ = ["app", "modules"]


def _cargar_modulos() -> dict[str, dict[str, object]]:
    with open(RAIZ / "modulos.toml", "rb") as fichero:
        modulos: dict[str, dict[str, object]] = tomllib.load(fichero)["modulos"]
    return modulos


def _nombre_modulo(partes: list[str]) -> str | None:
    """Devuelve el segmento que cuelga de `app.modules`, si lo hay."""
    if len(partes) > len(PAQUETE_RAIZ) and partes[: len(PAQUETE_RAIZ)] == PAQUETE_RAIZ:
        return partes[len(PAQUETE_RAIZ)]
    return None


def _paquete_de(fichero: Path, raiz: Path) -> str:
    """Nombre punteado del paquete que contiene `fichero`."""
    return ".".join(["app", *fichero.relative_to(raiz).parent.parts])


def _imports_modulos_en(texto: str, paquete: str = "") -> list[str]:
    """Nombres de módulos que el texto importa a través de `app.modules`.

    `paquete` es el paquete punteado del fichero analizado (p. ej.
    `app.modules.users`) y solo se usa para resolver imports relativos.
    `ast.walk` recorre todo el árbol, así que se detectan imports dentro de
    funciones, condicionales, `TYPE_CHECKING` y `try/except`. Los imports
    dinámicos (`importlib.import_module`, `__import__` con cadenas) no son
    nodos de import del AST y no se detectan a propósito.
    """
    partes_paquete = paquete.split(".") if paquete else []
    nombres: list[str] = []
    for nodo in ast.walk(ast.parse(texto)):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                nombre = _nombre_modulo(alias.name.split("."))
                if nombre:
                    nombres.append(nombre)
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level > 0:
                # Un punto apunta al paquete propio; cada punto adicional sube un nivel.
                base = partes_paquete[: max(len(partes_paquete) - nodo.level + 1, 0)]
                destino = [*base, *nodo.module.split(".")] if nodo.module else base
            else:
                destino = nodo.module.split(".") if nodo.module else []
            nombre = _nombre_modulo(destino)
            if nombre:
                nombres.append(nombre)
            elif destino == PAQUETE_RAIZ:
                # `from app.modules import x` o `from .. import x`: los alias son módulos.
                for alias in nodo.names:
                    subnombre = _nombre_modulo([*destino, *alias.name.split(".")])
                    if subnombre:
                        nombres.append(subnombre)
    return list(dict.fromkeys(nombres))


def test_aislamiento_entre_modulos() -> None:
    """Un módulo solo importa de otros si figuran en su `depende_de`."""
    for nombre, definicion in _cargar_modulos().items():
        directorio = DIRECTORIO_MODULOS / str(nombre)
        assert directorio.is_dir(), f"El módulo '{nombre}' no existe en {directorio}"
        # "base" es la infraestructura común de todos los módulos, no un módulo.
        permitidos = {"base", str(nombre), *definicion["depende_de"]}  # type: ignore[misc]
        for fichero in directorio.rglob("*.py"):
            texto = fichero.read_text(encoding="utf-8")
            imports = _imports_modulos_en(texto, _paquete_de(fichero, DIRECTORIO_MODULOS))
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
        texto = fichero.read_text(encoding="utf-8")
        imports = _imports_modulos_en(texto, _paquete_de(fichero, DIRECTORIO_APP))
        assert not imports, (
            f"{fichero.relative_to(RAIZ)} importa de app.modules ({imports}); "
            "solo main.py y app/modules/__init__.py están permitidos"
        )


def test_detector_ast_formas_absolutas() -> None:
    """Cubre todas las formas absolutas de importar de `app.modules`."""
    casos: list[tuple[str, set[str]]] = [
        ("from app.modules.audit.servicio import Algo", {"audit"}),
        ("import app.modules.audit", {"audit"}),
        ("import app.modules.audit.router as r", {"audit"}),
        ("import app.modules.audit.router", {"audit"}),
        ("from app.modules import audit", {"audit"}),
        ("from app.modules import audit, users", {"audit", "users"}),
        ("from app.modules.audit import servicio as s", {"audit"}),
    ]
    for texto, esperados in casos:
        assert set(_imports_modulos_en(texto)) == esperados, texto


def test_detector_ast_imports_anidados() -> None:
    """Detecta imports en funciones, `if TYPE_CHECKING` y `try/except`."""
    texto = """\
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.modules.audit import x

def funcion():
    import app.modules.auth as a

try:
    from app.modules.users import y
except ImportError:
    pass
"""
    assert set(_imports_modulos_en(texto)) == {"audit", "auth", "users"}


def test_detector_ast_imports_relativos() -> None:
    """Resuelve imports relativos según el paquete del fichero."""
    usuarios = "app.modules.users"
    assert set(_imports_modulos_en("from ..audit import x", usuarios)) == {"audit"}
    assert set(_imports_modulos_en("from ..base import x", usuarios)) == {"base"}
    assert set(_imports_modulos_en("from .. import auth", usuarios)) == {"auth"}
    assert set(_imports_modulos_en("from ...auth import y", "app.modules.users.sub")) == {"auth"}


def test_detector_ast_ignora_lo_que_no_es_import() -> None:
    """Cadenas, docstrings y comentarios que imitan imports no cuentan."""
    texto = '''\
"""Documento que menciona app.modules.audit."""
x = "import app.modules.audit"
# import app.modules.auth
'''
    assert _imports_modulos_en(texto) == []