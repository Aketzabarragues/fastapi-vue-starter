"""Manejador del evento `auditoria` del módulo de auditoría."""

from sqlalchemy.orm import Session

from app.core.eventos import suscribir
from app.modules.audit.modelo import AuditLog
from app.modules.auth.modelo import User


def _registrar_entrada(
    *,
    db: Session,
    user: User | None,
    action: str,
    entity: str,
    detail: str | None = None,
    ip_address: str | None = None,
) -> None:
    """Añade la entrada de auditoría a la sesión actual, sin hacer commit."""
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            action=action,
            entity=entity,
            detail=detail,
            ip_address=ip_address,
        )
    )


def suscribir_auditoria() -> None:
    """Suscribe el manejador de auditoría al evento `auditoria`."""
    suscribir("auditoria", _registrar_entrada)