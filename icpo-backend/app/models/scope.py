from sqlalchemy import Column, Integer, String, Text, Boolean, JSON, DateTime
from sqlalchemy.sql import func
from app.database import Base


class ScopeParagraph(Base):
    __tablename__ = "scope_paragraphs"

    id = Column(Integer, primary_key=True, index=True)
    discipline = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    body_text = Column(Text, nullable=False)
    is_default = Column(Boolean, default=True)
    tags = Column(JSON, default=list)   # JSON array of strings

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
