from pathlib import Path

from typing import List, Optional

from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import Lead
from schemas import LeadCaptureRequest, LeadCaptureResponse

Base.metadata.create_all(bind=engine)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title="LeadAPI",
    description="Sağlık sektörü klinikleri için evrensel Lead toplama API'si",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/v1/leads/capture", response_model=LeadCaptureResponse, status_code=201)
def capture_lead(payload: LeadCaptureRequest, db: Session = Depends(get_db)):
    db_lead = Lead(**payload.model_dump())
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    return db_lead


@app.get("/api/v1/leads", response_model=List[LeadCaptureResponse])
def list_leads(
    clinic_id: Optional[str] = None,
    clinic_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Lead)
    if clinic_id:
        query = query.filter(Lead.clinic_id == clinic_id)
    if clinic_type:
        query = query.filter(Lead.clinic_type == clinic_type)
    return query.order_by(Lead.created_at.desc()).offset(skip).limit(limit).all()


@app.get("/", response_class=FileResponse)
def serve_frontend():
    return FileResponse(str(FRONTEND_DIR / "index.html"))
