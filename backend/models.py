from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func

from database import Base


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    clinic_id = Column(String(50), nullable=False, index=True)
    clinic_type = Column(String(20), nullable=False)  # hair, dental, aesthetic, eye ...
    full_name = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=False)
    notes = Column(Text, nullable=True)
    file_urls = Column(JSON, nullable=True)  # ["https://...", "https://..."]
    created_at = Column(DateTime(timezone=True), server_default=func.now())
