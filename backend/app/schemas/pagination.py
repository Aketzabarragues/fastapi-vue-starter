"""Esquemas de paginación genérica."""

from pydantic import BaseModel, Field


class Page[T](BaseModel):
    """Página de resultados con metadatos de paginación."""

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    pages: int = Field(ge=0)

    @property
    def has_next(self) -> bool:
        return self.page < self.pages


class PageParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=200)
