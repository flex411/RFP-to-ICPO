from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="contributor")
    # role: lead_pm | contributor | marketing | accounting | admin
    office_id = Column(Integer, ForeignKey("offices.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    office = relationship("Office", backref="users")
