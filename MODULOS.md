# Módulos

La aplicación se divide en módulos autónomos. Cada uno agrupa backend y
frontend en su propio directorio y se registra en un único punto de entrada.
**El manifiesto [`modulos.toml`](modulos.toml) es la fuente de verdad**: qué
módulos existen, de qué dependen y qué rutas borra cada uno.

## Estructura

```
backend/app/modules/<nombre>/  router, modelos, esquemas y arranque del módulo
frontend/src/modules/<nombre>/ rutas, menú, guardas, vistas, `sesion` e `iniciar`
backend/tests/<nombre>/        tests del módulo
```

La infraestructura común (`modules/base.py` en backend, `modules/base.ts` en
frontend) no es un módulo: todos pueden usarla. Un módulo solo importa de
otros módulos declarados en su `depende_de`.

Un módulo frontend puede aportar opcionalmente `sesion` (datos de sesión que
consumen las vistas base) e `iniciar` (arranque del módulo). Los tests del
frontend son `*.test.ts` junto al código, con vitest configurado en
`frontend/vitest.config.ts`.

## Registro

- Backend: `backend/app/modules/__init__.py` — import del módulo y entrada en
  `MODULOS` con el marcador `# modulo:<nombre>`. Solo `main.py` importa del
  registro.
- Frontend: `frontend/src/modules/index.ts` — `import * as <nombre>` y entrada
  en `MODULOS` con el marcador `// modulo:<nombre>`. Fuera de `src/modules/`
  solo el registro importa de `@/modules/<nombre>`.

El registro del frontend expone además `useSesion()`, que delega en el primer
módulo de `MODULOS` que declare `sesion`; si ninguno la declara, devuelve una
sesión anónima con valores neutros. Por eso el script de variantes no inyecta
código en el frontend: el registro resuelve él mismo el caso sin módulo de
sesión, y quitar un módulo solo exige borrar rutas y líneas de registro.

## Módulos actuales

| Módulo | Descripción | Depende de | Rutas que se borran |
|---|---|---|---|
| `health` | Endpoint de salud de la aplicación. | — | `backend/app/modules/health`, `backend/tests/health` |
| `audit` | Registro y consulta de la auditoría. | `auth` | `backend/app/modules/audit`, `backend/tests/audit`, `frontend/src/modules/audit` |
| `auth` | Autenticación, usuarios y sesiones. | — | `backend/app/modules/auth`, `backend/tests/auth`, `frontend/src/modules/auth` |
| `users` | Gestión administrativa de usuarios. | `auth` | `backend/app/modules/users`, `backend/tests/users`, `frontend/src/modules/users` |

Las rutas completas están en `modulos.toml`: backend, tests y frontend de cada
módulo (`health` no tiene frontend). `audit` depende de `auth` a nivel
de esquema (la FK de `audit_logs.user_id` apunta a `users.id`), no de código
Python. En el frontend los módulos comparten nombres con los del backend.

## Añadir un módulo

1. Crear `backend/app/modules/<nombre>/` con `__init__.py` que defina
   `modulo = Modulo(nombre="<nombre>", router=..., al_arrancar=...)`.
2. Registrarlo en `backend/app/modules/__init__.py` con el marcador
   `# modulo:<nombre>`.
3. Crear `frontend/src/modules/<nombre>/index.ts` con sus rutas y menú, y
   registrarlo en `frontend/src/modules/index.ts` con `// modulo:<nombre>`.
   El módulo puede aportar opcionalmente `sesion` e `iniciar` (contrato en
   `modules/base.ts`).
4. Añadir su sección al manifiesto `modulos.toml` (descripción, `depende_de`,
   `rutas`, `registro`).
5. Escribir sus tests en `backend/tests/<nombre>/` y, si procede, sus tests
   del frontend como `*.test.ts` junto al código.

## Quitar un módulo

1. Quitar su línea del registro de backend y del registro de frontend (con su
   marcador) y los imports correspondientes.
2. Borrar sus rutas: las listadas en `modulos.toml` (backend, tests y frontend).
3. Quitar su sección del manifiesto `modulos.toml`.
4. Regenerar las migraciones: `cd backend && rm alembic/versions/*.py &&
   uv run alembic revision --autogenerate -m "migracion-inicial"`.
5. Verificar: `make test && make lint && cd frontend && npm run build`
   (`make test` ejecuta pytest del backend y vitest del frontend).

## Verificación de variantes

`scripts/verificar_variantes.py` comprueba que la aplicación sigue funcionando
tras quitar módulos: copia el repo a un directorio temporal, borra los módulos
indicados (rutas, registros y manifiesto), rechaza quitar un módulo del que
dependa otro mantenido y ejecuta `ruff`, `pytest`, `type-check`, `build` y
`npm test`. Si quedan modelos, regenera la migración inicial de Alembic en la
copia.

```bash
make variantes MODULOS="audit users"                      # variante sin audit ni users
python scripts/verificar_variantes.py --sin audit          # equivalente directo
python scripts/verificar_variantes.py --sin audit users --sin-frontend
```

El aislamiento entre módulos lo comprueban `backend/tests/test_modulos_aislados.py`
(backend, con el AST de Python) y `backend/tests/test_modulos_frontend.py`
(frontend, resolviendo los imports con el compilador de TypeScript vía
`frontend/scripts/analizar_imports.mjs`) contra el manifiesto.