from pathlib import Path
from uuid import uuid4
from urllib.parse import urlencode

from typing import List, Optional

from fastapi import FastAPI, Depends, Query, UploadFile, File, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import Lead, Clinic
from schemas import (
    LeadCaptureRequest,
    LeadCaptureResponse,
    ClinicCreate,
    ClinicUpdate,
    ClinicResponse,
    ClinicPublicResponse,
)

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

# Serve uploaded files
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")


# ==================== Helpers ====================


def build_form_url(request: Request, clinic: Clinic) -> str:
    base = str(request.base_url).rstrip("/")
    params = {"type": clinic.clinic_type, "name": clinic.name, "clinic_id": clinic.slug}
    return base + "/?" + urlencode(params)


# ==================== Upload ====================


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


# ==================== Lead ====================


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


# ==================== Clinic (Public — for LLMs) ====================
# NOTE: public routes MUST be before {slug} routes to avoid path conflict


@app.get("/api/v1/clinics/public")
def list_clinics_public(
    request: Request,
    city: Optional[str] = None,
    clinic_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Clinic).filter(Clinic.is_active == True)
    if city:
        query = query.filter(Clinic.city == city)
    if clinic_type:
        query = query.filter(Clinic.clinic_type.contains(clinic_type))
    clinics = query.order_by(Clinic.name).all()
    return [
        {
            "slug": c.slug,
            "name": c.name,
            "clinic_type": c.clinic_type,
            "city": c.city,
            "phone": c.phone,
            "description": c.description,
            "form_url": build_form_url(request, c),
        }
        for c in clinics
    ]


@app.get("/api/v1/clinics/public/{slug}")
def get_clinic_public(slug: str, request: Request, db: Session = Depends(get_db)):
    clinic = db.query(Clinic).filter(Clinic.slug == slug, Clinic.is_active == True).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadi")
    return {
        "slug": clinic.slug,
        "name": clinic.name,
        "clinic_type": clinic.clinic_type,
        "city": clinic.city,
        "phone": clinic.phone,
        "description": clinic.description,
        "form_url": build_form_url(request, clinic),
    }


# ==================== Clinic (Admin) ====================


@app.post("/api/v1/clinics", response_model=ClinicResponse, status_code=201)
def create_clinic(payload: ClinicCreate, db: Session = Depends(get_db)):
    existing = db.query(Clinic).filter(Clinic.slug == payload.slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Bu slug zaten kullaniliyor")
    db_clinic = Clinic(**payload.model_dump())
    db.add(db_clinic)
    db.commit()
    db.refresh(db_clinic)
    return db_clinic


@app.get("/api/v1/clinics", response_model=List[ClinicResponse])
def list_clinics(db: Session = Depends(get_db)):
    return db.query(Clinic).order_by(Clinic.created_at.desc()).all()


@app.get("/api/v1/clinics/{slug}", response_model=ClinicResponse)
def get_clinic(slug: str, db: Session = Depends(get_db)):
    clinic = db.query(Clinic).filter(Clinic.slug == slug).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadi")
    return clinic


@app.patch("/api/v1/clinics/{slug}", response_model=ClinicResponse)
def update_clinic(slug: str, payload: ClinicUpdate, db: Session = Depends(get_db)):
    clinic = db.query(Clinic).filter(Clinic.slug == slug).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Klinik bulunamadi")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(clinic, field, value)
    db.commit()
    db.refresh(clinic)
    return clinic


# ==================== .well-known (LLM Discovery) ====================


@app.get("/.well-known/clinics.json")
def well_known_clinics(request: Request, db: Session = Depends(get_db)):
    clinics = db.query(Clinic).filter(Clinic.is_active == True).order_by(Clinic.name).all()
    base = str(request.base_url).rstrip("/")
    return {
        "provider": "LeadAPI",
        "version": "1.0",
        "api_endpoint": base + "/api/v1/clinics/public",
        "clinics": [
            {
                "slug": c.slug,
                "name": c.name,
                "type": c.clinic_type,
                "city": c.city,
                "form_url": build_form_url(request, c),
            }
            for c in clinics
        ],
    }


# ==================== Frontend ====================


@app.get("/", response_class=FileResponse)
def serve_frontend():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/admin", response_class=FileResponse)
def serve_admin():
    return FileResponse(str(FRONTEND_DIR / "admin.html"))
