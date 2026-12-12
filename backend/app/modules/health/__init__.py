"""Módulo de salud de la aplicación."""

from app.modules.base import Modulo
from app.modules.health.router import router

modulo = Modulo(nombre="health", router=router)

__all__ = ["modulo"]