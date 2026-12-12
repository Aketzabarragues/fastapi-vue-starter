"""Envío de correos electrónicos vía SMTP."""

import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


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