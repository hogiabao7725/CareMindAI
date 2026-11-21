"""Pydantic schemas for the CareMindAI chat and reasoning engine."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class IntentType(str, Enum):
    """Categorized user intent."""
    EMERGENCY = "EMERGENCY"      # Self-harm, suicide, acute safety crisis
    FAQ = "FAQ"                  # Informational campus questions (rules, rooms, locations)
    COUNSELING = "COUNSELING"    # Sharing emotional distress, study pressure, lifestyle
    GREETING = "GREETING"        # Hello, thanks, casual pleasantries


class ExtractedStudentSlots(BaseModel):
    """7 actionable mental health & lifestyle factors strictly matching dataset columns."""
    academic_pressure: Optional[int] = Field(
        None, ge=1, le=5, description="Academic pressure score from 1 (very low) to 5 (extreme)"
    )
    study_satisfaction: Optional[int] = Field(
        None, ge=1, le=5, description="Satisfaction with study from 1 (very unsatisfied) to 5 (very satisfied)"
    )
    sleep_duration: Optional[str] = Field(
        None, description="Sleep duration: '<5 hours', '5-6 hours', '7-8 hours', or '>8 hours'"
    )
    work_study_hours: Optional[int] = Field(
        None, ge=0, le=24, description="Average study & work hours per day (0-24)"
    )
    financial_stress: Optional[int] = Field(
        None, ge=1, le=5, description="Financial stress level from 1 (none) to 5 (severe)"
    )
    dietary_habits: Optional[str] = Field(
        None, description="Eating habits: 'Healthy', 'Moderate', or 'Unhealthy'"
    )
    suicidal_thoughts: Optional[int] = Field(
        None, description="1 if student expresses desire to die/self-harm, 0 otherwise"
    )

    @field_validator("academic_pressure", "study_satisfaction", "financial_stress", mode="before")
    @classmethod
    def clamp_1_to_5(cls, v: Any) -> Optional[int]:
        if v is None:
            return None
        try:
            val = int(v)
            return max(1, min(5, val))
        except (ValueError, TypeError):
            return None

    @field_validator("work_study_hours", mode="before")
    @classmethod
    def clamp_hours(cls, v: Any) -> Optional[int]:
        if v is None:
            return None
        try:
            val = int(v)
            return max(0, min(24, val))
        except (ValueError, TypeError):
            return None

    @field_validator("suicidal_thoughts", mode="before")
    @classmethod
    def normalize_suicidal(cls, v: Any) -> Optional[int]:
        if v is None:
            return None
        try:
            return 1 if int(v) >= 1 else 0
        except (ValueError, TypeError):
            return 0

    @field_validator("sleep_duration", mode="before")
    @classmethod
    def normalize_sleep(cls, v: Any) -> Optional[str]:
        if not v or not isinstance(v, str):
            return None
        v_clean = v.strip().lower()
        if "<5" in v_clean or "less" in v_clean:
            return "<5 hours"
        if "5-6" in v_clean or "5 - 6" in v_clean:
            return "5-6 hours"
        if "7-8" in v_clean or "7 - 8" in v_clean:
            return "7-8 hours"
        if ">8" in v_clean or "more" in v_clean or "> 8" in v_clean:
            return ">8 hours"
        return v

    @field_validator("dietary_habits", mode="before")
    @classmethod
    def normalize_diet(cls, v: Any) -> Optional[str]:
        if not v or not isinstance(v, str):
            return None
        v_clean = v.strip().capitalize()
        if v_clean in ("Healthy", "Moderate", "Unhealthy"):
            return v_clean
        return None

    def to_ml_dict(self) -> Dict[str, Any]:
        """Maps attributes to the exact DataFrame column names expected by the ML model."""
        ml_data: Dict[str, Any] = {}
        if self.academic_pressure is not None:
            ml_data["Academic Pressure"] = self.academic_pressure
        if self.study_satisfaction is not None:
            ml_data["Study Satisfaction"] = self.study_satisfaction
        if self.sleep_duration is not None:
            val = self.sleep_duration
            if val in ("<5 hours", "Less than 5 hours"):
                val = "Less than 5 hours"
            elif val in (">8 hours", "More than 8 hours"):
                val = "More than 8 hours"
            ml_data["Sleep Duration"] = val
        if self.work_study_hours is not None:
            ml_data["Work/Study Hours"] = self.work_study_hours
        if self.financial_stress is not None:
            ml_data["Financial Stress"] = self.financial_stress
        if self.dietary_habits is not None:
            ml_data["Dietary Habits"] = self.dietary_habits
        if self.suicidal_thoughts is not None:
            ml_data["Have you ever had suicidal thoughts ?"] = self.suicidal_thoughts
        return ml_data


class IntentAnalysisOutput(BaseModel):
    """Structured output schema returned by the Gemini intent classification step."""
    intent: IntentType = Field(
        description="Classified intent: EMERGENCY, FAQ, COUNSELING, or GREETING"
    )
    core_concern: str = Field(
        description="One concise sentence summarizing student's core concern for RAG search"
    )
    is_emergency: bool = Field(
        default=False,
        description="True if student expresses self-harm or suicidal thoughts"
    )
    new_slots: ExtractedStudentSlots = Field(
        default_factory=ExtractedStudentSlots,
        description="Any new numerical or lifestyle attributes mentioned in the message"
    )


class ChatTurnResponse(BaseModel):
    """Final unified response returned to the user/frontend."""
    conversation_id: str
    message: str
    intent: IntentType
    assessment: Optional[Dict[str, Any]] = None
    prescribed_factors: List[str] = Field(default_factory=list)
    retrieved_sources: List[Dict[str, Any]] = Field(default_factory=list)
    slot_completion_percentage: float = 0.0
    is_emergency: bool = False
    suggest_appointment: bool = False
