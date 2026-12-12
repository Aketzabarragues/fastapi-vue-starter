# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Unreleased]

### Added

- Modularización de la aplicación en módulos autónomos (`health`, `auth`,
  `users`, `audit`): infraestructura de módulos en backend (dataclass `Modulo`,
  bus de eventos en memoria), manifiesto `modulos.toml` como fuente de verdad
  y registro único de módulos en backend y frontend.
- Tests de aislamiento contra el manifiesto:
  `backend/tests/test_modulos_aislados.py` y
  `backend/tests/test_modulos_frontend.py`.
- Script `scripts/verificar_variantes.py` (`make variantes MODULOS="..."`):
  copia el repo a un directorio temporal, desmonta los módulos indicados y
  verifica que la app sigue funcionando.
- Contrato opcional `sesion` e `iniciar` en los módulos del frontend; el
  registro (`frontend/src/modules/index.ts`) expone `useSesion()` y delega en
  el primer módulo que aporta sesión (sesión anónima si ninguno la aporta).
- Tests del frontend con vitest (`*.test.ts` junto al código,
  `frontend/vitest.config.ts`): arranque asíncrono de `main.ts`, cliente `api`
  y renovación de sesión de auth.
- `frontend/scripts/analizar_imports.mjs`: analizador de imports del frontend
  con el compilador de TypeScript, usado por el test de aislamiento.

### Changed

- El script de variantes ya no inyecta código en el frontend: el registro
  resuelve por sí mismo la sesión anónima, así que quitar un módulo solo exige
  borrar rutas y líneas de registro. Además de `ruff`, `pytest`, `type-check`
  y `build`, la verificación de variantes ejecuta `npm test`.
- Detección de imports entre módulos: backend con el AST de Python (antes
  regex) y frontend con el compilador de TypeScript.
- Arranque de módulos del frontend en serie con `await` antes de `app.mount()`;
  un `iniciar()` que rechaza se reporta por `console.error` y no impide el
  montaje.
- `make test` ejecuta pytest del backend y vitest del frontend.
- Documentación de módulos actualizada (`README.md`, `MODULOS.md`,
  `AGENTS.md`, `frontend/README.md`).

### Fixed

- Las rutas de frontend de cada módulo se declaran en `modulos.toml` (antes el
  manifiesto solo listaba backend y tests).
- La sesión se restaura al recargar: si el access token ha caducado pero el refresh
  sigue vigente, la aplicación renueva y reintenta en vez de expulsar al usuario al
  login.
- El login con credenciales incorrectas ya no lanza una renovación inútil.
- El refresh sin cookie de refresh no consume intentos del límite por IP.
- La dependencia `@vue/compiler-sfc` del detector de imports queda declarada en
  `package.json`.