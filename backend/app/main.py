"""Punto de entrada de la aplicación FastAPI.

Sirve la API y, opcionalmente, la SPA compilada en `backend/static/`.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal, create_all, engine
from app.models.user import User
from app.modules import MODULOS

logger = logging.getLogger(__name__)


def _static_dir() -> Path:
    """Directorio de estáticos, compatible con empaquetado PyInstaller (`sys._MEIPASS`)."""
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir is not None:
        return Path(bundle_dir) / "static"
    return Path(__file__).resolve().parent.parent / "static"


def _ensure_first_superuser() -> None:
    """Crea el usuario admin inicial si no existe."""
    db = SessionLocal()
    try:
        existing = (
            db.query(User)
            .filter(User.email == settings.FIRST_SUPERUSER_EMAIL.lower())
            .first()
        )
        if existing is not None:
            return
        user = User(
            email=settings.FIRST_SUPERUSER_EMAIL.lower(),
            full_name="Administrador",
            hashed_password=hash_password(settings.FIRST_SUPERUSER_PASSWORD),
            role="admin",
            is_active=True,
        )
        db.add(user)
        db.commit()
        logger.info("Usuario admin inicial creado: %s", user.email)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Prepara la base de datos y el usuario inicial antes de servir."""
    create_all()
    db = SessionLocal()
    try:
        for _modulo in MODULOS:
            if _modulo.al_arrancar is not None:
                _modulo.al_arrancar(db)
    finally:
        db.close()
    _ensure_first_superuser()
    logger.info("Backend %s iniciado (entorno: %s)", settings.APP_NAME, settings.ENVIRONMENT)
    yield
    engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Plantilla full-stack FastAPI + Vue 3",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Añade cabeceras de seguridad a todas las respuestas."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-XSS-Protection", "0")
    response.headers.setdefault(
        "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
    )
    if settings.is_production:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Devuelve los errores de validación con el formato de la API."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()},
    )


for _modulo in MODULOS:
    if _modulo.router is not None:
        api_router.include_router(_modulo.router)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


def _resolve_static_file(static_dir: Path, full_path: str) -> Path | None:
    """Resuelve `full_path` dentro de `static_dir` sin permitir salir del directorio.

    Devuelve la ruta solo si el fichero existe y está dentro de `static_dir`.
    """
    base = static_dir.resolve()
    try:
        candidate = (static_dir / full_path).resolve()
        if not candidate.is_relative_to(base) or not candidate.is_file():
            return None
    except (OSError, ValueError):
        # ValueError: bytes nulos en la ruta; OSError: errores de E/S al resolver.
        return None
    return candidate


def _mount_spa(app: FastAPI, static_dir: Path) -> None:
    """Monta los estáticos de la SPA y activa el fallback a `index.html`."""
    if not static_dir.exists():
        logger.warning("No se encontró el directorio de estáticos en %s", static_dir)
        return

    assets_dir = static_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    index_file = static_dir / "index.html"
    if not index_file.exists():
        logger.warning("No se encontró index.html en %s", static_dir)
        return

    @app.get("/", include_in_schema=False)
    @app.head("/", include_in_schema=False)
    async def spa_index() -> FileResponse:
        return FileResponse(index_file)

    @app.get("/{full_path:path}", include_in_schema=False)
    @app.head("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str) -> FileResponse:
        """Sirve un asset estático o cae en `index.html` para las rutas del router."""
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="No encontrado")
        candidate = _resolve_static_file(static_dir, full_path)
        if candidate is not None:
            return FileResponse(candidate)
        return FileResponse(index_file)


_mount_spa(app, _static_dir())
