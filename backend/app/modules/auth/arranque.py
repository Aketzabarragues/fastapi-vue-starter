"""Tareas de arranque del módulo auth."""

import logging

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.auth.modelo import User
from app.modules.auth.security import hash_password

logger = logging.getLogger(__name__)


def al_arrancar(db: Session) -> None:
    """Crea el usuario admin inicial si no existe."""
    existing = (
        db.query(User)
        .filter(User.email == settings.FIRST_SUPERUSER_EMAIL.lower())
        .first()
    )
    if existing is not None:
        return
    user = User(
        email=settings.FIRST_SUPERUSER_EMAIL.lower(),
        full_name="Administrador",
        hashed_password=hash_password(settings.FIRST_SUPERUSER_PASSWORD),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.commit()
    logger.info("Usuario admin inicial creado: %s", user.email)