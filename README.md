# fastapi-vue-starter

Plantilla full-stack lista para producción: FastAPI + Vue 3 + TypeScript, con autenticación por
cookies, RBAC, auditoría, panel de administración y pruebas automatizadas.

## Stack

**Backend** — Python 3.12+, FastAPI, Pydantic v2 (`pydantic-settings`), SQLAlchemy 2.0, Alembic,
`pwdlib[argon2]`, PyJWT, `aiosmtplib`, gestionado con `uv`.

**Frontend** — Vue 3 (`<script setup lang="ts">`), TypeScript estricto, Vite, Tailwind CSS v4,
shadcn-vue, Pinia, Vue Router, `lucide-vue-next`, `@tanstack/vue-table`, `vee-validate` + `zod`.

## Arranque rápido

```bash
cp .env.example .env          # ajusta SECRET_KEY y las credenciales iniciales
make install                  # dependencias Python y Node
make migrate                  # crea las tablas (users, audit_logs)
make dev                      # backend :8000 y frontend :5173
```

Abre `http://127.0.0.1:5173` e inicia sesión con `FIRST_SUPERUSER_EMAIL` /
`FIRST_SUPERUSER_PASSWORD` (por defecto `admin@example.com` / `admin1234`).

## Producción

```bash
make build                    # compila la SPA hacia backend/static/
cd backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

FastAPI sirve la SPA desde `/` con fallback a `index.html` para las rutas del router, y los
estáticos de `/assets`. La resolución de rutas soporta `sys._MEIPASS` para empaquetado con
PyInstaller.

## Ejecutable portable

```bash
make bundle    # compila la SPA si falta y genera el exe con PyInstaller
```

El resultado queda en `backend/dist/fastapi-vue-starter` (`fastapi-vue-starter.exe` en Windows):
un único fichero autocontenido, sin necesidad de Python ni Node en la máquina destino.

Al ejecutarse:

- Busca el primer puerto libre desde el 8000 y abre el navegador en `http://127.0.0.1:<puerto>`.
- Crea junto al ejecutable `app.db` (base de datos SQLite) y `.secret_key` (clave JWT aleatoria
  generada una sola vez, permisos 0600 en POSIX). Borrar ambos resetea la aplicación.
- Flags: `--no-browser` (no abrir el navegador) y `--port N` (forzar puerto).

Notas: el build requiere Node/npm (la SPA se compila hacia `backend/static/` antes de
empaquetar; si falta `index.html`, `build_exe.py` lanza `npm run build` en `frontend/`).
PyInstaller se instala con el extra `dev` (`uv sync --extra dev`).

## Scripts de Windows

Tres `.bat` en la raíz, autocontenidos: basta con hacer doble clic, no hay comandos manuales.

```bat
setup_win.bat
run_win.bat
build_exe_win.bat
```

| Script | Qué hace |
|---|---|
| `setup_win.bat` | Copia `.env.example` → `.env` si falta, crea `backend\.venv`, instala dependencias (`uv sync --extra dev` si hay `uv` en el PATH; si no, `pip` con el venv) y aplica `alembic upgrade head` desde `backend/`. Si la BD ya tiene tablas, avisa y continúa. |
| `run_win.bat` | Ejecuta `setup_win.bat` automáticamente si faltan `.env` o `.venv`, instala dependencias de Node si faltan, compila el frontend hacia `backend/static/` y arranca Uvicorn en `http://127.0.0.1:8000` en una ventana aparte; abre el navegador. |
| `build_exe_win.bat` | Ejecuta el setup, compila el frontend, limpia `backend\dist` y `backend\build`, y genera el ejecutable con PyInstaller: `backend\dist\fastapi-vue-starter.exe`. |

Requisitos previos: Windows 10/11, Python 3.12+ en el PATH (si no usas `uv`) y Node.js
20.19+ o 22.12+ (lo exige Vite 8). `uv` en el PATH es opcional: sin él se usa `pip` y el
venv. Los tres scripts son idempotentes: puedes relanzarlos sin romper nada.

## Estructura

```
modulos.toml           Manifiesto de módulos (fuente de verdad de dependencias y rutas)
MODULOS.md             Cómo están organisados los módulos y cómo añadir/quitar uno
scripts/
  verificar_variantes.py  Verifica que la app funciona tras quitar módulos
backend/
  app/main.py            FastAPI, lifespan, cabeceras de seguridad, CORS, estáticos SPA
  app/core/              config.py (Settings), correo.py (SMTP), eventos.py (bus en memoria)
  app/db/                base.py (Base declarativa) y session.py (engine/Session)
  app/schemas/           pagination.py
  app/modules/           base.py (contrato Modulo), health/, auth/, users/, audit/
  alembic/versions/      Migraciones (la inicial cubre users, password_reset_tokens, audit_logs)
  tests/                 pytest + httpx AsyncClient sobre SQLite en memoria, por módulo
frontend/
  vitest.config.ts       Tests del frontend (vitest); *.test.ts junto al código
  scripts/analizar_imports.mjs  Analizador de imports (compilador de TypeScript)
  src/lib/api.ts         Cliente fetch con credentials y refresh automático ante 401
  src/stores/            ui.ts (tema, sidebar)
  src/router/index.ts    Rutas construidas desde el registro de módulos
  src/layouts/           AppShell.vue
  src/views/             Dashboard, NotFound
  src/components/ui/     Primitivas shadcn-vue
  src/modules/           base.ts (contrato), registro index.ts, auth/, users/, audit/
```

## Módulos

La aplicación se divide en módulos autónomos (`health`, `auth`, `users`,
`audit`), cada uno con su backend (`app/modules/<m>/`), su frontend
(`src/modules/<m>/`) y sus tests. El manifiesto `modulos.toml` declara sus
dependencias y rutas; los tests de aislamiento lo comprueban. Un módulo
frontend puede aportar opcionalmente `sesion` e `iniciar`; el registro expone
`useSesion()`. Detalles y procedimientos en [`MODULOS.md`](MODULOS.md).

Para verificar que la aplicación sigue funcionando tras quitar módulos:

```bash
make variantes MODULOS="audit users"
```

## API

| Método | Ruta | Acceso |
|---|---|---|
| `GET` | `/api/v1/health` | público |
| `POST` | `/api/v1/auth/login` | público |
| `POST` | `/api/v1/auth/refresh` | cookie de refresh |
| `POST` | `/api/v1/auth/logout` | público |
| `GET` | `/api/v1/auth/me` | autenticado |
| `POST` | `/api/v1/auth/forgot-password` | público |
| `POST` | `/api/v1/auth/reset-password` | token de un solo uso |
| `POST` | `/api/v1/auth/change-password` | autenticado |
| `GET` | `/api/v1/users` | admin |
| `POST` | `/api/v1/users` | admin |
| `GET` | `/api/v1/users/{id}` | admin |
| `PATCH` | `/api/v1/users/{id}` | admin |
| `DELETE` | `/api/v1/users/{id}` | admin |
| `POST` | `/api/v1/users/{id}/reset-password` | admin |
| `GET` | `/api/v1/audit` | admin |

Documentación interactiva: `http://127.0.0.1:8000/api/docs`.

## Configuración

Todas las variables están en `.env.example`. Las relevantes:

| Variable | Por defecto | Descripción |
|---|---|---|
| `ENVIRONMENT` | `development` | `development`, `staging`, `production` o `test` |
| `SECRET_KEY` | — | Clave de firma JWT (mínimo 16 caracteres) |
| `DATABASE_URL` | `sqlite:///./app.db` | SQLite, PostgreSQL o SQL Server |
| `AUTH_MODE` | `jwt_cookie` | `jwt_cookie` o `local_desktop` |
| `ENABLE_EMAIL_FLOWS` | `false` | Activa el envío de correo SMTP |
| `FIRST_SUPERUSER_EMAIL` | `admin@example.com` | Administrador inicial |
| `FIRST_SUPERUSER_PASSWORD` | `admin1234` | Contraseña del administrador inicial |
| `RESET_TOKEN_EXPIRE_MINUTES` | `60` | Caducidad de los tokens de restablecimiento de contraseña |

**Guardas de producción**: con `ENVIRONMENT=production` la aplicación **no arranca** (fallo de
arranque, no un aviso) si `SECRET_KEY` o `FIRST_SUPERUSER_PASSWORD` siguen con su valor por
defecto, o si `AUTH_MODE=local_desktop`.

**Modo `local_desktop`**: solo es accesible desde loopback (`127.0.0.1` / `::1`); desde
cualquier otra dirección el backend responde 403. No está permitido en producción.

**Revocación por `token_version`**: cada usuario lleva una columna `token_version` que se
incrusta como claim `tv` en los JWT. Cambiar o restablecer la contraseña, desactivar una cuenta
o cerrar sesión incrementa ese contador, de modo que todos los tokens emitidos antes quedan
invalidados.

**Rate limit**: el contador de intentos de login vive en memoria y solo vale para un
proceso/worker. Con varios workers (`--workers N`) o varias instancias, cada uno lleva su propio
contador; para limitación global se necesitaría un almacén compartido (p. ej. Redis).

Bases de datos alternativas:

```bash
cd backend && uv sync --extra postgres   # psycopg[binary]
cd backend && uv sync --extra mssql      # pyodbc
```

## Verificación

```bash
cd backend && uv run ruff check . && uv run pytest
cd frontend && npm run type-check && npm test && npm run build
```
