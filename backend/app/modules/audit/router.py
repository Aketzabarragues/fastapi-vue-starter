"""Consulta de la auditoría, reservada al rol `admin`."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from app.modules.audit.esquemas import AuditLogOut
from app.modules.audit.modelo import AuditLog
from app.modules.auth.deps import AdminUser, DbSession
from app.modules.auth.modelo import User
from app.schemas.pagination import Page

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=Page[AuditLogOut])
def list_audit_logs(
    db: DbSession,
    _admin: AdminUser,
    action: Annotated[str | None, Query(max_length=100)] = None,
    entity: Annotated[str | None, Query(max_length=100)] = None,
    user_id: Annotated[int | None, Query()] = None,
    search: Annotated[str | None, Query(max_length=255)] = None,
    date_from: Annotated[datetime | None, Query()] = None,
    date_to: Annotated[datetime | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 20,
) -> Page[AuditLogOut]:
    """Lista la auditoría con filtros y paginación."""
    stmt = select(AuditLog)
    count_stmt = select(func.count()).select_from(AuditLog)

    filters = []
    if action:
        filters.append(AuditLog.action == action)
    if entity:
        filters.append(AuditLog.entity == entity)
    if user_id is not None:
        filters.append(AuditLog.user_id == user_id)
    if date_from is not None:
        filters.append(AuditLog.created_at >= date_from)
    if date_to is not None:
        filters.append(AuditLog.created_at <= date_to)
    if search:
        pattern = f"%{search.lower()}%"
        filters.append(
            or_(
                func.lower(AuditLog.action).like(pattern),
                func.lower(AuditLog.entity).like(pattern),
                func.lower(func.coalesce(AuditLog.detail, "")).like(pattern),
            )
        )

    for f in filters:
        stmt = stmt.where(f)
        count_stmt = count_stmt.where(f)

    total = db.execute(count_stmt).scalar_one()
    stmt = stmt.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = db.execute(stmt).scalars().all()

    emails = {
        u.id: u.email
        for u in db.execute(select(User).where(User.id.in_({r.user_id for r in rows if r.user_id})))
        .scalars()
        .all()
    }

    items = [
        AuditLogOut(
            id=r.id,
            user_id=r.user_id,
            user_email=emails.get(r.user_id) if r.user_id else None,
            action=r.action,
            entity=r.entity,
            detail=r.detail,
            ip_address=r.ip_address,
            created_at=r.created_at,
        )
        for r in rows
    ]
    pages = (total + page_size - 1) // page_size
    return Page[AuditLogOut](
        items=items, total=total, page=page, page_size=page_size, pages=pages
    )