"""Tests de aislamiento de los módulos del frontend (`frontend/src`).

Fuente de verdad de dependencias: `modulos.toml` (el mismo que usa el backend;
los módulos del frontend llevan los mismos nombres: auth, users, audit).

Reglas:
- Fuera de `frontend/src/modules/<m>/` solo el registro (`modules/index.ts`)
  puede importar de `@/modules/<m>`.
- `@/modules/base` es infraestructura: solo lo importan el registro y los
  módulos.
- Entre módulos solo se permite lo declarado en `depende_de` del manifiesto.
"""

import re
from pathlib import Path
from typing import cast

from tests.test_modulos_aislados import _cargar_modulos

RAIZ = Path(__file__).resolve().parents[2]
SRC = RAIZ / "frontend" / "src"
DIRECTORIO_MODULOS = SRC / "modules"
REGISTRO = DIRECTORIO_MODULOS / "index.ts"
BASE = DIRECTORIO_MODULOS / "base.ts"

# Cualquier forma de import: `from '@/modules/<m>'`, `from '@/modules/<m>/x'`,
# `import('@/modules/<m>/x')`.
_PATRON_IMPORT = re.compile(r"@/modules/([A-Za-z0-9_-]+)")


def _ficheros_frontend() -> list[Path]:
    ficheros = [*SRC.rglob("*.ts"), *SRC.rglob("*.vue")]
    return sorted(fichero for fichero in ficheros if "node_modules" not in fichero.parts)


def _modulo_de(fichero: Path) -> str | None:
    """Nombre del módulo frontend que contiene el fichero, o None si está fuera."""
    try:
        relativo = fichero.relative_to(DIRECTORIO_MODULOS)
    except ValueError:
        return None
    partes = relativo.parts
    return partes[0] if len(partes) > 1 else None


def test_solo_el_registro_importa_modulos_fuera_de_modulos() -> None:
    """Fuera de `src/modules/`, nadie importa de `@/modules/<m>` salvo el registro."""
    for fichero in _ficheros_frontend():
        if fichero == REGISTRO or _modulo_de(fichero) is not None:
            continue
        imports = _PATRON_IMPORT.findall(fichero.read_text(encoding="utf-8"))
        assert not imports, (
            f"{fichero.relative_to(RAIZ)} importa de @/modules/{imports[0]}; "
            "fuera de src/modules/ solo el registro (modules/index.ts) puede hacerlo"
        )


def test_base_solo_se_importa_desde_modulos_o_el_registro() -> None:
    """`@/modules/base` es infraestructura: registro y módulos, nadie más."""
    for fichero in _ficheros_frontend():
        if fichero in (BASE, REGISTRO) or _modulo_de(fichero) is not None:
            continue
        imports = _PATRON_IMPORT.findall(fichero.read_text(encoding="utf-8"))
        assert "base" not in imports, (
            f"{fichero.relative_to(RAIZ)} importa @/modules/base; "
            "base solo puede importarse desde modules/ o el registro"
        )


def test_dependencias_entre_modulos_frontend_segun_manifiesto() -> None:
    """Un módulo frontend solo importa de otros si figuran en su `depende_de`."""
    modulos = _cargar_modulos()
    existentes = sorted(
        directorio.name for directorio in DIRECTORIO_MODULOS.iterdir() if directorio.is_dir()
    )
    for nombre in existentes:
        assert nombre in modulos, f"El módulo frontend '{nombre}' no está en modulos.toml"
        dependencias = set(cast("list[str]", modulos[nombre]["depende_de"]))
        for fichero in sorted((DIRECTORIO_MODULOS / nombre).rglob("*")):
            if fichero.suffix not in {".ts", ".vue"}:
                continue
            imports = _PATRON_IMPORT.findall(fichero.read_text(encoding="utf-8"))
            # "base" es infraestructura común, no un módulo: siempre permitido.
            ilegal = [
                otro
                for otro in imports
                if otro != "base" and otro != nombre and otro not in dependencias
            ]
            assert not ilegal, (
                f"El módulo '{nombre}' importa de forma no declarada: {ilegal} "
                f"(en {fichero.relative_to(RAIZ)}); declarado: {sorted(dependencias)}"
            )


def test_script_variantes_sin_codigo_del_frontend() -> None:
    """El script de variantes solo edita registros: nada de código de la app.

    La sesión anónima de las variantes sin auth la define el registro del
    frontend (`modules/index.ts`); el script no debe inyectar código.
    """
    script = (RAIZ / "scripts" / "verificar_variantes.py").read_text(encoding="utf-8")
    for cadena in ("computed(", "useSesion"):
        assert cadena not in script, (
            f"verificar_variantes.py contiene {cadena!r}: el código del frontend "
            "pertenece al registro (modules/index.ts), no al script de variantes"
        )