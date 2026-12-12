"""Registro de módulos de la aplicación.

Importar este paquete registra todos los módulos y sus modelos en `Base.metadata`.
"""

# Los modelos actuales viven en `app.models`; al moverlos a sus módulos
# (bloque C) este import se elimina y los registra cada módulo por su cuenta.
from app import models  # noqa: F401
from app.modules import audit, health
from app.modules.base import Modulo

MODULOS: list[Modulo] = [
    health.modulo,  # modulo:health
    audit.modulo,  # modulo:audit
]

__all__ = ["MODULOS", "Modulo"]