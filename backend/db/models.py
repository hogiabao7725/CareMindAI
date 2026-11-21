"""SQLAlchemy ORM models for CareMindAI database."""

import uuid
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON

from backend.db.session import Base

# Use JSON type which seamlessly maps to JSONB in PostgreSQL and JSON in SQLite
JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class KnowledgeChunk(Base):
    """Knowledge base chunk with content, metadata, and embedding vector."""

    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    content = Column(Text, nullable=False)
    # Map attribute 'metadata_info' to table column 'metadata' (to avoid conflict with Base.metadata)
    metadata_info = Column("metadata", JSON_TYPE, nullable=False, default=dict)
    embedding = Column(JSON_TYPE, nullable=False, default=list)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "content": self.content,
            "metadata": self.metadata_info,
            "embedding": self.embedding,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Conversation(Base):
    """Multi-turn student chat session with extracted slots and message history."""

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_code = Column(String(50), nullable=True, index=True)
    messages = Column(JSON_TYPE, nullable=False, default=list)
    extracted_slots = Column(JSON_TYPE, nullable=False, default=dict)
    status = Column(String(20), default="active", nullable=False)  # active, completed, emergency
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    assessments = relationship("Assessment", back_populates="conversation", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="conversation")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "student_code": self.student_code,
            "messages": self.messages,
            "extracted_slots": self.extracted_slots,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Assessment(Base):
    """Quantitative machine learning depression risk screening result."""

    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    risk_score = Column(Float, nullable=False)  # 0.0 to 1.0 probability
    risk_level = Column(String(20), nullable=False)  # Green, Amber, Red
    top_factors = Column(JSON_TYPE, nullable=False, default=list)
    model_inputs = Column(JSON_TYPE, nullable=False, default=dict)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # Relationship back to conversation
    conversation = relationship("Conversation", back_populates="assessments")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "risk_score": self.risk_score,
            "risk_percentage": f"{self.risk_score * 100:.1f}%",
            "risk_level": self.risk_level,
            "top_factors": self.top_factors,
            "model_inputs": self.model_inputs,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Appointment(Base):
    """Confidential consultation appointment booking for VKU Counseling Room A104."""

    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ref_code = Column(String(20), unique=True, nullable=False, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
    )
    student_name = Column(String(100), nullable=False)
    contact = Column(String(50), nullable=False)
    preferred_date = Column(Date, nullable=False)
    time_slot = Column(String(50), nullable=False)
    status = Column(String(20), default="Pending", nullable=False)  # Pending, Confirmed, Completed, Cancelled
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # Relationship back to conversation
    conversation = relationship("Conversation", back_populates="appointments")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "ref_code": self.ref_code,
            "conversation_id": self.conversation_id,
            "student_name": self.student_name,
            "contact": self.contact,
            "preferred_date": self.preferred_date.isoformat() if self.preferred_date else None,
            "time_slot": self.time_slot,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
