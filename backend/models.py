from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Boolean
from sqlalchemy.sql import func

from database import Base


class Clinic(Base):
    __tablename__ = "clinics"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(50), unique=True, nullable=False, index=True)  # URL-safe ID: "dr-mehmet-dis"
    name = Column(String(200), nullable=False)                          # "Dr. Mehmet Dis Klinigi"
    clinic_type = Column(String(100), nullable=False)                   # "dental" or "dental,aesthetic"
    city = Column(String(100), nullable=True)                           # "Ankara"
    phone = Column(String(20), nullable=True)                           # Clinic phone
    description = Column(Text, nullable=True)                           # Short about text
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    clinic_id = Column(String(50), nullable=False, index=True)
    clinic_type = Column(String(20), nullable=False)
    full_name = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=False)
    notes = Column(Text, nullable=True)
    file_urls = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
