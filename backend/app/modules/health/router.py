"""Endpoint de salud: comprueba la conexión real a la base de datos."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db

# Dependencia de sesión propia: el módulo health no depende de auth.
DbSession = Annotated[Session, Depends(get_db)]

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: DbSession) -> dict[str, object]:
    """Devuelve el estado de la aplicación y verifica la conexión a la BD."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover - depende del entorno
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Base de datos no disponible: {exc}",
        ) from exc
    return {"status": "ok", "database": "ok"}