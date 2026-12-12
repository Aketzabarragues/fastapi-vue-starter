"""Infraestructura común de los módulos de la aplicación."""

from collections.abc import Callable
from dataclasses import dataclass

from fastapi import APIRouter
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class Modulo:
    """Módulo de la aplicación: router opcional y tareas de arranque."""

    nombre: str
    router: APIRouter | None = None
    al_arrancar: Callable[[Session], None] | None = None