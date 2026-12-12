"""Módulo de gestión administrativa de usuarios."""

from app.modules.base import Modulo
from app.modules.users.router import router as router_users

# El alias `router_users` evita eclipsar el submódulo `app.modules.users.router`:
# los tests lo importan como módulo para monkeypatchear su namespace.
modulo = Modulo(nombre="users", router=router_users)

__all__ = ["modulo"]