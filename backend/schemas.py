from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime


# ---- Lead ----

class LeadCaptureRequest(BaseModel):
    clinic_id: str
    clinic_type: str
    full_name: str
    phone: str
    notes: Optional[str] = None
    file_urls: Optional[List[str]] = None


class LeadCaptureResponse(BaseModel):
    id: int
    clinic_id: str
    clinic_type: str
    full_name: str
    phone: str
    notes: Optional[str]
    file_urls: Optional[List[str]]
    created_at: datetime

    model_config = {"from_attributes": True}


# ---- Clinic ----

class ClinicCreate(BaseModel):
    slug: str
    name: str
    clinic_type: str          # "dental" or "dental,aesthetic"
    city: Optional[str] = None
    phone: Optional[str] = None
    description: Optional[str] = None


class ClinicUpdate(BaseModel):
    name: Optional[str] = None
    clinic_type: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ClinicResponse(BaseModel):
    id: int
    slug: str
    name: str
    clinic_type: str
    city: Optional[str]
    phone: Optional[str]
    description: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ClinicPublicResponse(BaseModel):
    slug: str
    name: str
    clinic_type: str
    city: Optional[str]
    phone: Optional[str]
    description: Optional[str]
    form_url: str              # auto-generated form link

    model_config = {"from_attributes": True}
