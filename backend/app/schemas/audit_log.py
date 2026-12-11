"""Esquemas de auditoría."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AuditLogOut(BaseModel):
    id: int
    user_id: int | None
    user_email: str | None = None
    action: str
    entity: str
    detail: str | None
    ip_address: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AuditLogCreate(BaseModel):
    action: str = Field(max_length=100)
    entity: str = Field(max_length=100)
    detail: str | None = None
