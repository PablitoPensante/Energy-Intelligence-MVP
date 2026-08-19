from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from .models import Category, ScrapeStrategy


class SourceBase(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: Category
    url: HttpUrl
    strategy: ScrapeStrategy = ScrapeStrategy.html
    selector: str = Field(default="body", max_length=255)
    refresh_minutes: int = Field(default=60, ge=5, le=10080)
    active: bool = True


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    category: Category | None = None
    url: HttpUrl | None = None
    strategy: ScrapeStrategy | None = None
    selector: str | None = Field(default=None, max_length=255)
    refresh_minutes: int | None = Field(default=None, ge=5, le=10080)
    active: bool | None = None


class SourceRead(SourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class RecordBase(BaseModel):
    source_id: int
    title: str = Field(min_length=2, max_length=220)
    summary: str = Field(min_length=2)
    value: str | None = Field(default=None, max_length=120)
    risk_level: str = Field(default="medio", pattern="^(bajo|medio|alto|critico)$")
    payload: dict[str, Any] = Field(default_factory=dict)


class RecordCreate(RecordBase):
    pass


class RecordUpdate(BaseModel):
    source_id: int | None = None
    title: str | None = Field(default=None, min_length=2, max_length=220)
    summary: str | None = Field(default=None, min_length=2)
    value: str | None = Field(default=None, max_length=120)
    risk_level: str | None = Field(default=None, pattern="^(bajo|medio|alto|critico)$")
    payload: dict[str, Any] | None = None


class RecordRead(RecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    collected_at: datetime
    source: SourceRead | None = None


class DashboardSummary(BaseModel):
    total_sources: int
    active_sources: int
    total_records: int
    records_by_category: dict[str, int]
    records_by_risk: dict[str, int]
    latest_records: list[RecordRead]
