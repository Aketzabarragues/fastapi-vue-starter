"""Módulo de salud de la aplicación."""

from app.modules.base import Modulo
from app.modules.health.router import router as router_health

# El alias `router_health` evita eclipsar el submódulo `app.modules.health.router`:
# los tests lo importan como módulo para monkeypatchear su namespace.
modulo = Modulo(nombre="health", router=router_health)

__all__ = ["modulo"]