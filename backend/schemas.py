from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime


class LeadCaptureRequest(BaseModel):
    clinic_id: str
    clinic_type: str  # hair, dental, aesthetic, eye ...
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
