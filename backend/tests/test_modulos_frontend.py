"""Tests de aislamiento de los módulos del frontend (`frontend/src`).

Fuente de verdad de dependencias: `modulos.toml` (el mismo que usa el backend;
los módulos del frontend llevan los mismos nombres: auth, users, audit).

La detección la hace el compilador de TypeScript a través de
`frontend/scripts/analizar_imports.mjs` (invocado una sola vez con Node):
resuelve imports estáticos, `export ... from`, dinámicos (`import('...')`) y
en posición de tipo contra el alias `@` → `frontend/src`. Las menciones en
comentarios o cadenas no cuentan como dependencias.

Reglas:
- Fuera de `frontend/src/modules/<m>/` solo el registro (`modules/index.ts`)
  puede importar de `@/modules/<m>`.
- `@/modules/base` es infraestructura: solo lo importan el registro y los
  módulos.
- Entre módulos solo se permite lo declarado en `depende_de` del manifiesto.
"""

import json
import subprocess
from functools import cache
from pathlib import Path
from typing import cast

from tests.test_modulos_aislados import _cargar_modulos

RAIZ = Path(__file__).resolve().parents[2]
SRC = RAIZ / "frontend" / "src"
DIRECTORIO_MODULOS = SRC / "modules"
REGISTRO = DIRECTORIO_MODULOS / "index.ts"
BASE = DIRECTORIO_MODULOS / "base.ts"
DETECTOR = RAIZ / "frontend" / "scripts" / "analizar_imports.mjs"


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


def _ejecutar_detector(*argumentos: str) -> dict[str, object]:
    """Ejecuta el detector Node y devuelve su JSON; falla ruidosamente si error."""
    proceso = subprocess.run(
        ["node", str(DETECTOR), *argumentos], capture_output=True, text=True, check=False
    )
    assert proceso.returncode == 0, f"El detector de imports falló:\n{proceso.stderr}"
    resultado = json.loads(proceso.stdout)
    assert isinstance(resultado, dict), f"Salida inesperada del detector: {proceso.stdout!r}"
    return cast("dict[str, object]", resultado)


@cache
def _dependencias_por_fichero() -> dict[Path, list[str]]:
    """Fichero frontend → módulos de los que depende, según el compilador de TS."""
    ficheros_json = _ejecutar_detector().get("ficheros")
    assert isinstance(ficheros_json, list), "El detector no devolvió 'ficheros'"
    dependencias = {
        RAIZ / str(entrada["fichero"]): cast("list[str]", entrada["dependencias"])
        for entrada in cast("list[dict[str, object]]", ficheros_json)
    }
    # El detector debe cubrir exactamente el mismo árbol que este test.
    assert set(dependencias) == set(_ficheros_frontend()), (
        "El detector y el test no cubren los mismos ficheros del frontend"
    )
    return dependencias


def test_solo_el_registro_importa_modulos_fuera_de_modulos() -> None:
    """Fuera de `src/modules/`, nadie importa de `@/modules/<m>` salvo el registro."""
    for fichero, imports in sorted(_dependencias_por_fichero().items()):
        if fichero == REGISTRO or _modulo_de(fichero) is not None:
            continue
        assert not imports, (
            f"{fichero.relative_to(RAIZ)} importa de @/modules/{imports[0]}; "
            "fuera de src/modules/ solo el registro (modules/index.ts) puede hacerlo"
        )


def test_base_solo_se_importa_desde_modulos_o_el_registro() -> None:
    """`@/modules/base` es infraestructura: registro y módulos, nadie más."""
    for fichero, imports in sorted(_dependencias_por_fichero().items()):
        if fichero in (BASE, REGISTRO) or _modulo_de(fichero) is not None:
            continue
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
    dependencias_total = _dependencias_por_fichero()
    for nombre in existentes:
        assert nombre in modulos, f"El módulo frontend '{nombre}' no está en modulos.toml"
        dependencias = set(cast("list[str]", modulos[nombre]["depende_de"]))
        for fichero in sorted(dependencias_total):
            if _modulo_de(fichero) != nombre:
                continue
            imports = dependencias_total[fichero]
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


def test_detector_compilador_formas_de_import(tmp_path: Path) -> None:
    """El compilador detecta imports reales e ignora lo que no lo es.

    Casos que el análisis textual no podía distinguir: import dinámico real,
    import estático con alias, registro (no es dependencia de módulo),
    menciones en comentarios/cadenas, imports fuera de `modules/` e
    imports dentro de bloques `<script setup>` de ficheros `.vue`.
    """
    casos: list[tuple[str, str, list[str]]] = [
        ("const v = await import('@/modules/users/UsersAdminView.vue')\n", ".ts", ["users"]),
        ("import { algo } from '@/modules/audit/x'\n", ".ts", ["audit"]),
        ("import { MODULOS } from '@/modules'\n", ".ts", []),
        ("// @/modules/audit\nconst s = '@/modules/auth'\n", ".ts", []),
        ("import { ApiError } from '@/lib/api'\n", ".ts", []),
        ("import type { ModuloFrontend } from '@/modules/base'\n", ".ts", ["base"]),
        (
            '<script setup lang="ts">\n'
            "const v = await import('@/modules/audit/AuditView.vue')\n"
            "</script>\n",
            ".vue",
            ["audit"],
        ),
    ]
    for indice, (contenido, extension, esperadas) in enumerate(casos):
        fichero = tmp_path / f"caso_{indice}{extension}"
        fichero.write_text(contenido, encoding="utf-8")
        datos = _ejecutar_detector("--archivo", str(fichero))
        assert cast("list[str]", datos["dependencias"]) == esperadas, (
            f"{contenido!r} como {extension}: esperadas {esperadas}, "
            f"obtenidas {datos['dependencias']}"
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