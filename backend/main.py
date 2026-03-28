from pathlib import Path
from uuid import uuid4

from typing import List, Optional

from fastapi import FastAPI, Depends, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import Lead
from schemas import LeadCaptureRequest, LeadCaptureResponse

Base.metadata.create_all(bind=engine)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
UPLOADS_DIR = Path(__file__).resolve().parent / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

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

# Serve uploaded files at /uploads/filename
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")


@app.post("/api/v1/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    saved = []
    for f in files:
        ext = Path(f.filename).suffix.lower() if f.filename else ""
        unique_name = uuid4().hex[:12] + ext
        dest = UPLOADS_DIR / unique_name
        content = await f.read()
        dest.write_bytes(content)
        saved.append({
            "original_name": f.filename,
            "stored_name": unique_name,
            "url": "/uploads/" + unique_name,
            "size": len(content),
        })
    return {"files": saved}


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


@app.get("/admin", response_class=FileResponse)
def serve_admin():
    return FileResponse(str(FRONTEND_DIR / "admin.html"))
