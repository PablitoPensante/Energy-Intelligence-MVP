from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from . import crud, schemas
from .database import Base, SessionLocal, engine, get_db
from .models import Category, Record, Source
from .scraper import ScrapeError


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        crud.seed_sources(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Energy Intelligence MVP",
    description="API para scraping publico estrategico del sector electrico.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/sources", response_model=list[schemas.SourceRead])
def list_sources(db: Session = Depends(get_db)):
    return db.query(Source).order_by(Source.name).all()


@app.post("/sources", response_model=schemas.SourceRead, status_code=201)
def create_source(payload: schemas.SourceCreate, db: Session = Depends(get_db)):
    return crud.create_source(db, payload)


@app.patch("/sources/{source_id}", response_model=schemas.SourceRead)
def update_source(source_id: int, payload: schemas.SourceUpdate, db: Session = Depends(get_db)):
    return crud.update_source(db, source_id, payload)


@app.delete("/sources/{source_id}", status_code=204)
def delete_source(source_id: int, db: Session = Depends(get_db)):
    crud.delete_source(db, source_id)


@app.get("/records", response_model=list[schemas.RecordRead])
def list_records(
    category: Category | None = None,
    risk_level: str | None = Query(default=None, pattern="^(bajo|medio|alto|critico)$"),
    db: Session = Depends(get_db),
):
    query = db.query(Record).options(joinedload(Record.source)).join(Source)
    if category:
        query = query.filter(Source.category == category)
    if risk_level:
        query = query.filter(Record.risk_level == risk_level)
    records = query.order_by(desc(Record.collected_at)).limit(100).all()
    return [crud.serialize_record(record) for record in records]


@app.post("/records", response_model=schemas.RecordRead, status_code=201)
def create_record(payload: schemas.RecordCreate, db: Session = Depends(get_db)):
    return crud.create_record(db, payload)


@app.patch("/records/{record_id}", response_model=schemas.RecordRead)
def update_record(record_id: int, payload: schemas.RecordUpdate, db: Session = Depends(get_db)):
    return crud.update_record(db, record_id, payload)


@app.delete("/records/{record_id}", status_code=204)
def delete_record(record_id: int, db: Session = Depends(get_db)):
    crud.delete_record(db, record_id)


@app.post("/scrape/{source_id}", response_model=schemas.RecordRead)
def scrape_one(source_id: int, db: Session = Depends(get_db)):
    try:
        return crud.run_scrape(db, source_id)
    except ScrapeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/scrape", response_model=list[schemas.RecordRead])
def scrape_all(db: Session = Depends(get_db)):
    records = []
    sources = db.query(Source).filter(Source.active.is_(True)).all()
    for source in sources:
        try:
            records.append(crud.run_scrape(db, source.id))
        except ScrapeError:
            continue
    return records


@app.get("/dashboard/summary", response_model=schemas.DashboardSummary)
def summary(db: Session = Depends(get_db)):
    return crud.dashboard_summary(db)
