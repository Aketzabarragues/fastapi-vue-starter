"""Módulo de autenticación y usuarios."""

from app.modules.auth.arranque import al_arrancar
from app.modules.auth.router import router as router_auth
from app.modules.base import Modulo

# El alias `router_auth` evita eclipsar el submódulo `app.modules.auth.router`:
# los tests lo importan como módulo (`import ... as auth_endpoint`) para
# monkeypatchear su namespace.
modulo = Modulo(nombre="auth", router=router_auth, al_arrancar=al_arrancar)

__all__ = ["modulo"]