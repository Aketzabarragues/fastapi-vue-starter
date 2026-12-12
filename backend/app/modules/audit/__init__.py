"""Módulo de auditoría de la aplicación."""

from app.modules.audit.router import router
from app.modules.audit.suscripcion import suscribir_auditoria
from app.modules.base import Modulo

suscribir_auditoria()

modulo = Modulo(nombre="audit", router=router)

__all__ = ["modulo"]