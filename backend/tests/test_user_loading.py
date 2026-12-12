"""Verifica que db.get(User, id) no dispara SELECT extra a audit_logs."""

import pytest
from sqlalchemy import event
from sqlalchemy.orm import sessionmaker

from app.models.user import User

# El modelo AuditLog vive en el módulo `audit`: sin él no hay tabla que comprobar.
pytest.importorskip("app.modules.audit.modelo")

from app.modules.audit.modelo import AuditLog


def test_get_usuario_sin_consulta_extra_a_audit_logs(engine) -> None:
    sentencias: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def _contar(conn, cursor, statement, parameters, context, executemany) -> None:
        sentencias.append(statement)

    testing = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    preparacion = testing()
    usuario = User(
        email="carga@example.com",
        full_name="Carga Test",
        hashed_password="no-se-usa",
        role="viewer",
    )
    preparacion.add(usuario)
    preparacion.flush()
    usuario_id = usuario.id
    preparacion.add_all(
        AuditLog(user_id=usuario_id, action="login", entity="user", detail="prueba")
        for _ in range(3)
    )
    preparacion.commit()
    preparacion.close()

    # Sesión nueva: el identity map no cachea el objeto y la medición ve SQL real.
    medida = testing()
    sentencias.clear()
    obtenido = medida.get(User, usuario_id)
    medida.close()

    assert obtenido is not None
    assert any("from users" in s.lower() for s in sentencias)
    assert not any("audit_logs" in s.lower() for s in sentencias)