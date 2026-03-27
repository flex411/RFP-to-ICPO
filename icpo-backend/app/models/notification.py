from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, nullable=False)
    recipient_role = Column(String, nullable=True)
    recipient_email = Column(String, nullable=True)

    payload = Column(JSON, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    # delivery_status: pending | sent | failed
    delivery_status = Column(String, nullable=False, default="pending")

    related_proposal_id = Column(Integer, ForeignKey("proposals.id"), nullable=True)

    proposal = relationship("Proposal", back_populates="notifications")
