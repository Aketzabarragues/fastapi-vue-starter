# AGENTS.md

Guía de trabajo para agentes de IA y personas desarrolladoras en este repositorio.

## Comandos

Todo se orquesta desde el `Makefile` en la raíz.

| Comando | Qué hace |
|---|---|
| `make install` | Instala dependencias Python (`uv sync --extra dev`) y Node (`npm install`) |
| `make dev` | Levanta backend (`:8000`) y frontend (`:5173`) a la vez |
| `make dev-backend` | Solo Uvicorn con recarga |
| `make dev-frontend` | Solo Vite |
| `make build` | Compila la SPA hacia `backend/static/` |
| `make test` | `uv run pytest` en `backend/` + `npm test` en `frontend/` |
| `make lint` | `ruff check .` + `npm run type-check` |
| `make variantes` | Verifica la app sin los módulos indicados: `MODULOS="audit users"` |
| `make migrate` | `alembic upgrade head` |

Equivalentes directos:

```bash
cd backend && uv run pytest
cd backend && uv run ruff check .
cd frontend && npm run type-check
cd frontend && npm test
cd frontend && npm run build
```

## Scripts de Windows

Equivalente en doble clic para Windows (raíz del proyecto):

- `setup_win.bat` — copia `.env.example` → `.env` si falta, crea `backend\.venv`, instala
  dependencias (`uv sync --extra dev` si hay `uv` en el PATH; fallback a `pip`) y aplica
  `alembic upgrade head` **desde `backend/`** (tolera tablas ya creadas por `create_all()`).
- `run_win.bat` — llama a `setup_win.bat` automáticamente si faltan `.venv` o `.env`,
  hace `npm install`/`npm run build` en `frontend/` (el build escribe en `backend/static/`)
  y arranca Uvicorn en `http://127.0.0.1:8000` en una ventana aparte.
- `build_exe_win.bat` — setup + build del frontend + `python build_exe.py` desde `backend/`
  (PyInstaller del extra `dev`); limpia `backend/dist` y `backend/build` antes de compilar.

Los tres son idempotentes y se pueden relanzar sin romper nada. No sustituyen a los comandos
de `make` para desarrollo en Linux/macOS.

## Arquitectura

```
modulos.toml          Manifiesto de módulos: fuente de verdad (depende_de, rutas)
scripts/
  verificar_variantes.py  Comprueba que la app funciona quitando módulos
backend/
  app/
    main.py          FastAPI, lifespan, cabeceras de seguridad, CORS, estáticos SPA
    core/
      config.py      Settings (pydantic-settings) leídos de .env
      correo.py      Envío SMTP opcional (ENABLE_EMAIL_FLOWS)
      eventos.py     Bus de eventos en memoria para desacoplar módulos
    db/
      base.py        Base declarativa + mixin de timestamps
      session.py     Engine/Session según DATABASE_URL, PRAGMA SQLite, create_all
    schemas/         pagination.py
    modules/
      base.py        dataclass Modulo (router opcional + al_arrancar)
      __init__.py    Registro: MODULOS con marcadores `# modulo:<nombre>`
      health/        Endpoint de salud
      auth/          Autenticación, usuarios, sesiones, tokens de restablecimiento
      users/         CRUD administrativo de usuarios
      audit/         Registro y consulta de auditoría
  alembic/           Migraciones (la inicial las genera verificar_variantes)
  tests/             Pytest por módulo + test_modulos_aislados/test_modulos_frontend

frontend/
  vitest.config.ts  Tests del frontend (vitest); *.test.ts junto al código
  scripts/          analizar_imports.mjs (imports resueltos con el compilador de TS)
  src/
    lib/             api.ts (cliente fetch con refresh automático), types.ts, utils.ts
    stores/          ui.ts (tema, sidebar)
    router/          index.ts (rutas construidas desde el registro de módulos)
    layouts/         AppShell.vue (sidebar, breadcrumbs, tema, menú de usuario)
    views/           Dashboard, NotFound
    components/ui/   Primitivas shadcn-vue
    modules/
      base.ts        Contrato ModuloFrontend (rutas, menú, guarda, sesión, arranque)
      index.ts       Registro con marcadores `// modulo:<nombre>` y useSesion()
      auth/ users/ audit/
```

### Flujo de datos

1. En desarrollo, Vite hace proxy de `/api` y `/ws` a `http://127.0.0.1:8000`.
2. En producción, `npm run build` escribe la SPA en `backend/static/`; FastAPI la sirve
   desde `/` con fallback a `index.html` para las rutas del router.
3. La ruta de estáticos resuelve `sys._MEIPASS` para empaquetado futuro con PyInstaller.

## Módulos

Regla: **un módulo solo importa de su `depende_de`**. El manifiesto
`modulos.toml` es la fuente de verdad (descripción, dependencias, rutas y
marcador de registro). Los tests `backend/tests/test_modulos_aislados.py` y
`backend/tests/test_modulos_frontend.py` comprueban el aislamiento contra ese
manifiesto; si añades un import entre módulos, declara la dependencia allí.

Cada módulo se registra en un único punto: `backend/app/modules/__init__.py`
(marcador `# modulo:<nombre>`) y `frontend/src/modules/index.ts` (marcador
`// modulo:<nombre>`). Fuera de esos registros nadie importa de los módulos.

Para quitar un módulo: quitar su línea e import de ambos registros, borrar sus
rutas (las del manifiesto y `frontend/src/modules/<nombre>/`), quitar su
sección de `modulos.toml` y regenerar la migración inicial de Alembic. Para
comprobar que la app sigue funcionando sin él:

```bash
make variantes MODULOS="audit users"
python scripts/verificar_variantes.py --sin audit users   # equivalente directo
```

El script copia el repo a un directorio temporal, aplica el desmontaje y
ejecuta `ruff`, `pytest`, `type-check`, `build` y `npm test` en la copia. Más
detalle en [`MODULOS.md`](MODULOS.md).

## Reglas de estilo

- **Idioma**: documentación, comentarios y textos de interfaz en español. Los identificadores
  no llevan acentos ni anglicismos (`sincronizar`, `exportar_bloques`, `rutas`).
- **Python 3.12+**: type hints en todas las firmas, `ruff` limpio, línea de 100 caracteres.
- **Nombres**: `<prefijo>_<verbo>_<concepto>`, prefijo de dominio primero (`disp_`, `proc_`, `ent_`).
- **Sin shims**: nada de re-exportaciones ni aliases de compatibilidad. Si algo cambia de nombre,
  cambia de nombre.
- **Errores**: excepciones, nunca valores centinela que el llamador deba recordar comprobar.
- **TypeScript estricto**: sin `any` implícito, sin `@ts-ignore`. `npm run type-check` debe pasar.
- **Vue**: siempre `<script setup lang="ts">` y Composition API.
- **TanStack Table v9**: cada capacidad es una feature separada que debe listarse en
  `useTable({ features })` (por ejemplo `columnFilteringFeature`, `columnVisibilityFeature`,
  `rowPaginationFeature`). Omitir `columnVisibilityFeature` hace que `row.getVisibleCells()`
  lance TypeError y la tabla no renderice ninguna fila.

## Reglas de base de datos

- Migraciones Alembic obligatorias para cualquier cambio de esquema. El lifespan crea las tablas
  solo para arrancar sin Alembic; la migración sigue siendo la fuente de verdad.
- SQLite: `PRAGMA journal_mode=WAL` y `foreign_keys=ON` activos en cada conexión.
- PostgreSQL y SQL Server se activan con los extras `postgres` y `mssql` de `pyproject.toml`.
- Los tokens de restablecimiento se guardan **hasheados (SHA-256)** en `password_reset_tokens`;
  el token en claro nunca se almacena. `users.token_version` controla la revocación de sesiones.

## Autenticación

- Access token: 15 min. Refresh token: 7 días. Ambos en cookies `HttpOnly; SameSite=Lax`.
- Tokens de restablecimiento: hasheados (SHA-256) en `password_reset_tokens`, caducan según
  `RESET_TOKEN_EXPIRE_MINUTES` y son de un solo uso. Nunca se guarda el token en claro.
- Revocación por `token_version`: la columna `users.token_version` se incrusta como claim `tv`
  del JWT; cambiar contraseña, restablecerla, desactivar una cuenta o cerrar sesión invalida los
  tokens emitidos antes.
- `AUTH_MODE=jwt_cookie` para web; `AUTH_MODE=local_desktop` para aplicaciones de escritorio
  sin credenciales (resuelve el primer usuario de la base de datos). **Solo funciona desde
  loopback** (127.0.0.1 / ::1); desde cualquier otra dirección responde 403, y no está
  permitido en producción.
- Roles: `admin`, `editor`, `viewer`. El backend es la autoridad; la interfaz solo oculta
  acciones no autorizadas.
- El cliente HTTP renueva el access token automáticamente ante un `401` y reintenta la petición
  una sola vez.
- Restauración de sesión al recargar: `store.init()` pide el usuario; si el access token ha
  caducado pero el refresh sigue vigente, el cliente renueva y reintenta una sola vez, de modo
  que recargar la página no expulsa al usuario al login. `login` usa `skipRefresh: true`
  porque un 401 ahí son credenciales incorrectas, no una sesión caducada.
- El rate limit de login vive **en memoria, por proceso**: con varios workers o instancias cada
  uno lleva su propio contador.
- Un `POST /auth/refresh` sin cookie de refresh es una petición anónima y **no consume
  intentos** del límite por IP: una visita anónima no es un ataque y el límite es compartido
  por IP, así que varios usuarios detrás del mismo IP se bloquearían entre sí. Con cookie
  inválida, caducada, revocada o de usuario inactivo sí cuenta y aplica el límite con
  `Retry-After`.

## Antes de dar por terminada una tarea

```bash
cd backend && uv run ruff check . && uv run pytest
cd frontend && npm run type-check && npm test && npm run build
```

Los cuatro tienen que pasar. Sin excepciones: tests que no puedan fallar no prueban nada.
