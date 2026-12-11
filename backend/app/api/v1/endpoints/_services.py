"""Utilidades compartidas por los endpoints: auditoría y cliente de correo."""

import logging
from email.message import EmailMessage

import aiosmtplib
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit_log import AuditLog
from app.models.user import User

logger = logging.getLogger(__name__)


def register_audit(
    db: Session,
    *,
    user: User | None,
    action: str,
    entity: str,
    detail: str | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    """Registra una entrada de auditoría en la sesión actual."""
    entry = AuditLog(
        user_id=user.id if user else None,
        action=action,
        entity=entity,
        detail=detail,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


async def send_email(to: str, subject: str, body: str) -> bool:
    """Envía un correo vía SMTP. Devuelve `False` si el envío falla."""
    if not settings.ENABLE_EMAIL_FLOWS or not settings.SMTP_HOST:
        logger.info("Email deshabilitado; no se envía correo a %s", to)
        return False
    message = EmailMessage()
    message["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            start_tls=settings.SMTP_TLS,
        )
    except Exception:
        logger.exception("Fallo al enviar el correo a %s", to)
        return False
    return True
