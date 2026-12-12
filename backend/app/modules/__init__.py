"""Registro de módulos de la aplicación.

Importar este paquete registra todos los módulos y sus modelos en `Base.metadata`.
"""

from app.modules import audit, auth, health, users
from app.modules.base import Modulo

MODULOS: list[Modulo] = [
    health.modulo,  # modulo:health
    audit.modulo,  # modulo:audit
    auth.modulo,  # modulo:auth
    users.modulo,  # modulo:users
]

__all__ = ["MODULOS", "Modulo"]