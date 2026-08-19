from collections import Counter

from fastapi import HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from . import schemas
from .models import Category, Record, ScrapeStrategy, Source
from .scraper import scrape_source


def seed_sources(db: Session) -> None:
    if db.query(Source).count():
        return

    defaults = [
        Source(
            name="Open-Meteo Bogota",
            category=Category.clima,
            url="https://api.open-meteo.com/v1/forecast?latitude=4.6097&longitude=-74.0817&current=temperature_2m,wind_speed_10m,precipitation",
            strategy=ScrapeStrategy.json,
            selector="current",
            refresh_minutes=60,
        ),
        Source(
            name="Banco de la Republica - indicadores",
            category=Category.economia,
            url="https://www.banrep.gov.co/es/estadisticas/indicadores-economicos",
            strategy=ScrapeStrategy.html,
            selector="h1, h2, h3",
            refresh_minutes=240,
        ),
        Source(
            name="CREG noticias regulatorias",
            category=Category.regulacion,
            url="https://www.creg.gov.co/",
            strategy=ScrapeStrategy.html,
            selector="h1, h2, h3, .views-field-title",
            refresh_minutes=360,
        ),
        Source(
            name="UNGRD comunicados de riesgo",
            category=Category.seguridad,
            url="https://portal.gestiondelriesgo.gov.co/",
            strategy=ScrapeStrategy.html,
            selector="h1, h2, h3",
            refresh_minutes=360,
        ),
    ]
    db.add_all(defaults)
    db.commit()


def create_source(db: Session, payload: schemas.SourceCreate) -> Source:
    source = Source(**payload.model_dump(mode="json"))
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


def update_source(db: Session, source_id: int, payload: schemas.SourceUpdate) -> Source:
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Fuente no encontrada")
    for key, value in payload.model_dump(exclude_unset=True, mode="json").items():
        setattr(source, key, value)
    db.commit()
    db.refresh(source)
    return source


def delete_source(db: Session, source_id: int) -> None:
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Fuente no encontrada")
    db.delete(source)
    db.commit()


def serialize_record(record: Record) -> Record:
    return record


def create_record(db: Session, payload: schemas.RecordCreate) -> Record:
    if not db.get(Source, payload.source_id):
        raise HTTPException(status_code=404, detail="Fuente no encontrada")
    values = payload.model_dump()
    record = Record(**values)
    db.add(record)
    db.commit()
    db.refresh(record)
    return serialize_record(record)


def update_record(db: Session, record_id: int, payload: schemas.RecordUpdate) -> Record:
    record = db.get(Record, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    values = payload.model_dump(exclude_unset=True)
    if "source_id" in values and not db.get(Source, values["source_id"]):
        raise HTTPException(status_code=404, detail="Fuente no encontrada")
    for key, value in values.items():
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return serialize_record(record)


def delete_record(db: Session, record_id: int) -> None:
    record = db.get(Record, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    db.delete(record)
    db.commit()


def run_scrape(db: Session, source_id: int) -> Record:
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Fuente no encontrada")
    result = scrape_source(source)
    record = Record(
        source_id=source.id,
        title=result["title"],
        summary=result["summary"],
        value=result.get("value"),
        risk_level=result["risk_level"],
        payload=result["payload"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return serialize_record(record)


def dashboard_summary(db: Session) -> schemas.DashboardSummary:
    records = db.query(Record).options(joinedload(Record.source)).all()
    latest = (
        db.query(Record)
        .options(joinedload(Record.source))
        .order_by(desc(Record.collected_at))
        .limit(8)
        .all()
    )
    category_counts = Counter(record.source.category.value for record in records if record.source)
    risk_counts = Counter(record.risk_level for record in records)
    return schemas.DashboardSummary(
        total_sources=db.query(Source).count(),
        active_sources=db.query(Source).filter(Source.active.is_(True)).count(),
        total_records=len(records),
        records_by_category=dict(category_counts),
        records_by_risk=dict(risk_counts),
        latest_records=[serialize_record(record) for record in latest],
    )
