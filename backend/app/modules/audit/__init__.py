"""Módulo de auditoría de la aplicación."""

from app.modules.audit.router import router as router_audit
from app.modules.audit.suscripcion import suscribir_auditoria
from app.modules.base import Modulo

suscribir_auditoria()

# El alias `router_audit` evita eclipsar el submódulo `app.modules.audit.router`:
# los tests lo importan como módulo para monkeypatchear su namespace.
modulo = Modulo(nombre="audit", router=router_audit)

__all__ = ["modulo"]