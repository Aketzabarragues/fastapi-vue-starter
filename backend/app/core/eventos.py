"""Bus de eventos en memoria para desacoplar módulos."""

from collections.abc import Callable
from typing import Any

_manejadores: dict[str, list[Callable[..., None]]] = {}


def suscribir(evento: str, manejador: Callable[..., None]) -> None:
    """Registra un manejador para el evento indicado.

    Se ejecuta en el mismo hilo que emite el evento.
    """
    _manejadores.setdefault(evento, []).append(manejador)


def emitir(evento: str, **datos: Any) -> None:
    """Emite un evento a los manejadores suscritos (`manejador(**datos)`).

    Sin manejadores suscritos no hace nada. Si un manejador lanza, la
    excepción propaga: un fallo de auditoría no debe silenciarse.
    """
    for manejador in _manejadores.get(evento, []):
        manejador(**datos)
