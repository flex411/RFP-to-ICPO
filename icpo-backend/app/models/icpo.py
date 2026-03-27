from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class ICPO(Base):
    __tablename__ = "icpos"

    id = Column(Integer, primary_key=True, index=True)
    proposal_id = Column(Integer, ForeignKey("proposals.id"), nullable=False)
    sub_office_id = Column(Integer, ForeignKey("offices.id"), nullable=True)

    scope_summary = Column(Text, nullable=True)
    fee_amount = Column(Numeric(12, 2), nullable=True)
    terms = Column(Text, nullable=True)

    # status: pending | accepted | signed | rejected
    status = Column(String, nullable=False, default="pending")

    signed_at = Column(DateTime(timezone=True), nullable=True)
    signed_by = Column(String, nullable=True)
    signer_title = Column(String, nullable=True)
    signer_notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    proposal = relationship("Proposal", back_populates="icpos")
    sub_office = relationship("Office")
