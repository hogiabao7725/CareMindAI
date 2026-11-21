"""Standalone Depression Risk Assessment API Endpoint."""

from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException, status

from backend.schemas import DirectPredictRequest, DirectPredictResponse
from ml.src.pipeline.predictor import DepressionPredictor

router = APIRouter()

# Initialize predictor singleton once
predictor = DepressionPredictor()


@router.post(
    "",
    response_model=DirectPredictResponse,
    status_code=status.HTTP_200_OK,
    summary="Direct Student Depression Risk Screening",
    description="Calculates depression risk probability from structured survey questionnaire responses.",
)
def predict_depression_risk(
    payload: DirectPredictRequest,
) -> DirectPredictResponse:
    """Evaluates quantitative risk based on 7 actionable student lifestyle/academic features."""
    try:
        # Normalize sleep duration to match training set categories
        sleep_val = payload.sleep_duration
        if sleep_val in ("<5 hours", "Less than 5 hours"):
            sleep_val = "Less than 5 hours"
        elif sleep_val in (">8 hours", "More than 8 hours"):
            sleep_val = "More than 8 hours"

        # Construct input record matching ML pipeline columns
        student_data: Dict[str, Any] = {
            "Academic Pressure": payload.academic_pressure,
            "Study Satisfaction": payload.study_satisfaction,
            "Sleep Duration": sleep_val,
            "Work/Study Hours": payload.work_study_hours,
            "Financial Stress": payload.financial_stress,
            "Dietary Habits": payload.dietary_habits,
            "Have you ever had suicidal thoughts ?": payload.suicidal_thoughts,
            "Age": payload.age or 21,
            "CGPA": payload.cgpa or 7.7,
            "Gender": payload.gender or "Male",
        }

        result = predictor.predict(student_data)
        risk_score = result["risk_score"]

        # Map clinical risk level
        if risk_score >= 0.65 or payload.suicidal_thoughts == 1:
            risk_level = "Red"
        elif risk_score >= 0.35:
            risk_level = "Amber"
        else:
            risk_level = "Green"

        # Determine top contributing factors
        top_factors: List[str] = []
        if payload.suicidal_thoughts == 1:
            top_factors.append("Have you ever had suicidal thoughts ?")
        if payload.academic_pressure >= 4:
            top_factors.append("Academic Pressure")
        if sleep_val in ("Less than 5 hours", "5-6 hours"):
            top_factors.append("Sleep Duration")
        if payload.work_study_hours >= 9:
            top_factors.append("Work/Study Hours")
        if payload.financial_stress >= 4:
            top_factors.append("Financial Stress")
        if payload.study_satisfaction <= 2:
            top_factors.append("Study Satisfaction")
        if payload.dietary_habits.lower() == "unhealthy":
            top_factors.append("Dietary Habits")

        if not top_factors:
            top_factors = ["Academic Pressure"]

        return DirectPredictResponse(
            prediction=result["prediction"],
            risk_score=risk_score,
            risk_percentage=result["risk_percentage"],
            risk_level=risk_level,
            verdict=result["verdict"],
            top_factors=top_factors[:3],
            recommended_action=result["recommended_action"],
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}",
        )
