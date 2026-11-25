"""Pydantic schemas for the CareMindAI FastAPI Web API layer."""

from datetime import date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# =============================================================================
# 1. CHAT & CONVERSATION SCHEMAS
# =============================================================================

class ChatRequest(BaseModel):
    """Student incoming message payload."""
    message: str = Field(..., min_length=1, description="Student message text")
    conversation_id: Optional[str] = Field(
        None, max_length=36, description="Existing conversation UUID or None to create a new session"
    )
    student_code: Optional[str] = Field(
        None, max_length=50, description="Optional Student ID / Code (e.g. 22GIT001)"
    )


class ChatResponse(BaseModel):
    """Unified conversational turn response returned to the frontend."""
    conversation_id: str
    message: str
    intent: str
    assessment: Optional[Dict[str, Any]] = None
    prescribed_factors: List[str] = Field(default_factory=list)
    retrieved_sources: List[Dict[str, Any]] = Field(default_factory=list)
    slot_completion_percentage: float = 0.0
    is_emergency: bool = False
    suggest_appointment: bool = False


class ConversationHistoryResponse(BaseModel):
    """Full message history and state for resuming a conversation."""
    conversation_id: str
    student_code: Optional[str] = None
    status: str
    extracted_slots: Dict[str, Any] = Field(default_factory=dict)
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    assessment: Optional[Dict[str, Any]] = None
    slot_completion_percentage: float = 0.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 2. STANDALONE ML RISK PREDICTION SCHEMAS
# =============================================================================

class DirectPredictRequest(BaseModel):
    """Direct screening survey questionnaire inputs (7 actionable factors)."""
    academic_pressure: int = Field(..., ge=1, le=5, description="1 (Very low) to 5 (Extreme)")
    study_satisfaction: int = Field(..., ge=1, le=5, description="1 (Very unsatisfied) to 5 (Very satisfied)")
    sleep_duration: str = Field(..., description="'<5 hours', '5-6 hours', '7-8 hours', or '>8 hours'")
    work_study_hours: int = Field(..., ge=0, le=24, description="Average study & work hours per day")
    financial_stress: int = Field(..., ge=1, le=5, description="1 (None) to 5 (Severe)")
    dietary_habits: str = Field(..., description="'Healthy', 'Moderate', or 'Unhealthy'")
    suicidal_thoughts: int = Field(0, ge=0, le=1, description="1 if student has had suicidal thoughts, 0 otherwise")
    age: Optional[int] = Field(21, ge=16, le=35, description="Student age")
    cgpa: Optional[float] = Field(7.7, ge=0.0, le=10.0, description="Current CGPA / Academic score")
    gender: Optional[str] = Field("Male", description="'Male' or 'Female'")


class DirectPredictResponse(BaseModel):
    """Output from the standalone ML screening endpoint."""
    prediction: int
    risk_score: float
    risk_percentage: str
    risk_level: str
    verdict: str
    top_factors: List[str] = Field(default_factory=list)
    recommended_action: str


# =============================================================================
# 3. APPOINTMENT BOOKING SCHEMAS (ROOM A104)
# =============================================================================

class AppointmentCreateRequest(BaseModel):
    """Booking request for confidential consultation at VKU Room A104."""
    student_name: str = Field(..., min_length=2, max_length=100, description="Student full name")
    contact: str = Field(..., min_length=5, max_length=50, description="Phone number, email or Zalo")
    preferred_date: date = Field(..., description="Preferred consultation date (YYYY-MM-DD)")
    time_slot: str = Field(
        ...,
        description="Available slot: '08:00 - 09:30', '09:30 - 11:00', '13:30 - 15:00', or '15:00 - 16:30'"
    )
    conversation_id: Optional[str] = Field(None, max_length=36, description="Related conversation ID if booked from chat")


class AppointmentResponse(BaseModel):
    """Confirmed appointment record with unique tracking reference code."""
    id: int
    ref_code: str
    conversation_id: Optional[str] = None
    student_name: str
    contact: str
    preferred_date: str
    time_slot: str
    status: str
    created_at: Optional[str] = None


# =============================================================================
# 4. SYSTEM HEALTH SCHEMAS
# =============================================================================

class HealthCheckResponse(BaseModel):
    """API and database health check report."""
    status: str
    database: str
    knowledge_base_chunks: int
    model_service: str
    environment: str
