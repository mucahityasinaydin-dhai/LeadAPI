from pathlib import Path

from fastapi import FastAPI, Depends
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


@app.get("/", response_class=FileResponse)
def serve_frontend():
    return FileResponse(str(FRONTEND_DIR / "index.html"))
