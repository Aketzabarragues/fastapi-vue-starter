"""Endpoint de salud: comprueba la conexión real a la base de datos."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from app.api.deps import DbSession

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
