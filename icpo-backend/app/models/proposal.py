from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Proposal(Base):
    __tablename__ = "proposals"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    client_name = Column(String, nullable=True)
    project_name = Column(String, nullable=True)
    project_description = Column(Text, nullable=True)

    lead_office_id = Column(Integer, ForeignKey("offices.id"), nullable=True)
    lead_contact_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # status: draft | sent_to_client | awarded | lost | no_go
    status = Column(String, nullable=False, default="draft")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    sent_at = Column(DateTime(timezone=True), nullable=True)
    awarded_at = Column(DateTime(timezone=True), nullable=True)

    lead_office = relationship("Office", foreign_keys=[lead_office_id])
    lead_contact = relationship("User", foreign_keys=[lead_contact_id])
    discipline_sections = relationship("DisciplineSection", back_populates="proposal", cascade="all, delete-orphan")
    icpos = relationship("ICPO", back_populates="proposal", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="proposal", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="proposal")
    general_scope_lines = relationship(
        "ProposalScopeLine", back_populates="proposal",
        cascade="all, delete-orphan", order_by="ProposalScopeLine.order_index",
    )
