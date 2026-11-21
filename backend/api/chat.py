"""Chat and Conversational AI API Endpoints."""

import uuid
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.db.models import Conversation
from backend.db.session import get_db
from backend.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
)
from ml.src.chat.engine import CareMindChatEngine

router = APIRouter()

# Initialize ChatEngine singleton once at module level to reuse trained models and embeddings
chat_engine = CareMindChatEngine()


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Process Student Conversational Turn",
    description="Analyzes student message, extracts features, performs RAG/safety triage, and triggers ML screening if applicable.",
)
def send_message(
    payload: ChatRequest,
) -> ChatResponse:
    """Processes a message from a student and returns an empathetic, safety-aware response."""
    try:
        turn_res = chat_engine.process_message(
            user_message=payload.message,
            conversation_id=payload.conversation_id,
            student_code=payload.student_code,
        )

        return ChatResponse(
            conversation_id=turn_res.conversation_id,
            message=turn_res.message,
            intent=turn_res.intent.value,
            assessment=turn_res.assessment,
            prescribed_factors=turn_res.prescribed_factors,
            retrieved_sources=turn_res.retrieved_sources,
            slot_completion_percentage=turn_res.slot_completion_percentage,
            is_emergency=turn_res.is_emergency,
            suggest_appointment=turn_res.suggest_appointment,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while processing message: {str(e)}",
        )


@router.get(
    "/history/{conversation_id}",
    response_model=ConversationHistoryResponse,
    summary="Get Conversation Message History",
    description="Retrieves the full message history and extracted health factor state for an existing conversation.",
)
def get_conversation_history(
    conversation_id: str,
    db: Session = Depends(get_db),
) -> ConversationHistoryResponse:
    """Fetches past chat turns and state for a conversation session."""
    conv = db.query(Conversation).filter_by(id=conversation_id).first()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation '{conversation_id}' not found.",
        )

    return ConversationHistoryResponse(
        conversation_id=conv.id,
        student_code=conv.student_code,
        status=conv.status,
        extracted_slots=conv.extracted_slots or {},
        messages=conv.messages or [],
        created_at=conv.created_at.isoformat() if conv.created_at else None,
        updated_at=conv.updated_at.isoformat() if conv.updated_at else None,
    )


@router.post(
    "/new",
    summary="Create New Conversation Session",
    description="Generates and persists a new conversation ID for starting a clean consultation session.",
)
def create_new_session(
    student_code: Optional[str] = Query(None, description="Optional Student ID / Code"),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    """Generates a fresh UUID and initializes a conversation session in PostgreSQL."""
    new_id = str(uuid.uuid4())
    conv = Conversation(
        id=new_id,
        student_code=student_code,
        messages=[],
        extracted_slots={},
        status="active",
    )
    db.add(conv)
    db.commit()
    return {
        "conversation_id": new_id,
        "status": "active",
        "message": "New conversation session ready.",
    }
