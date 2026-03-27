from sqlalchemy import Column, Integer, String, JSON
from app.database import Base


class Office(Base):
    __tablename__ = "offices"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    code = Column(String(2), nullable=True)       # 2-digit company code
    disciplines = Column(JSON, default=list)       # JSON array of discipline strings
    contact_email = Column(String, nullable=True)
    accounting_contact_email = Column(String, nullable=True)
    marketing_contact_email = Column(String, nullable=True)
    address = Column(String, nullable=True)
    biller_email = Column(String, nullable=True)
    aka_name = Column(String, nullable=True)
