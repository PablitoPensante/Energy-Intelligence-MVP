from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Category(str, Enum):
    clima = "clima"
    seguridad = "seguridad"
    economia = "economia"
    regulacion = "regulacion"


class ScrapeStrategy(str, Enum):
    html = "html"
    json = "json"


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[Category] = mapped_column(SqlEnum(Category), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    strategy: Mapped[ScrapeStrategy] = mapped_column(SqlEnum(ScrapeStrategy), default=ScrapeStrategy.html)
    selector: Mapped[str] = mapped_column(String(255), default="body")
    refresh_minutes: Mapped[int] = mapped_column(Integer, default=60)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    records: Mapped[list["Record"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class Record(Base):
    __tablename__ = "records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    value: Mapped[str | None] = mapped_column(String(120), nullable=True)
    risk_level: Mapped[str] = mapped_column(String(30), default="medio")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    source: Mapped[Source] = relationship(back_populates="records")
