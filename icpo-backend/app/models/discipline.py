from sqlalchemy import Column, Integer, String, ForeignKey, JSON, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class DisciplineSection(Base):
    __tablename__ = "discipline_sections"

    id = Column(Integer, primary_key=True, index=True)
    proposal_id = Column(Integer, ForeignKey("proposals.id"), nullable=False)
    office_id = Column(Integer, ForeignKey("offices.id"), nullable=True)

    discipline = Column(String, nullable=False)   # e.g. "MEP", "Acoustics"
    # fee_format: phase_breakdown | total_only | lump_sum
    fee_format = Column(String, nullable=True, default="lump_sum")
    fee_data = Column(JSON, nullable=True)         # JSON fee breakdown
    exclusions = Column(JSON, default=list)        # JSON array of strings

    # status: invited | accepted | declined | submitted
    status = Column(String, nullable=False, default="invited")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    proposal = relationship("Proposal", back_populates="discipline_sections")
    office = relationship("Office")
    scope_paragraphs = relationship(
        "DisciplineScopeParagraph",
        back_populates="discipline_section",
        cascade="all, delete-orphan",
    )


class DisciplineScopeParagraph(Base):
    """Join table linking DisciplineSection to ScopeParagraph with per-proposal overrides."""
    __tablename__ = "discipline_scope_paragraphs"

    id = Column(Integer, primary_key=True, index=True)
    discipline_section_id = Column(Integer, ForeignKey("discipline_sections.id"), nullable=False)
    scope_paragraph_id = Column(Integer, ForeignKey("scope_paragraphs.id"), nullable=False)

    order_index = Column(Integer, default=0)
    override_text = Column(String, nullable=True)   # if set, replaces body_text for this proposal
    is_included = Column(Boolean, default=True)

    discipline_section = relationship("DisciplineSection", back_populates="scope_paragraphs")
    scope_paragraph = relationship("ScopeParagraph")
