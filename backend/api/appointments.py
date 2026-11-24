"""Appointment Booking API Endpoints for VKU Counseling Room A104."""

import uuid
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.db.models import Appointment, Conversation
from backend.db.session import get_db
from backend.schemas import (
    AppointmentCreateRequest,
    AppointmentResponse,
)

router = APIRouter()


def generate_ref_code() -> str:
    """Generates a memorable unique reference tracking code like VKU-CARE-8F2A1C."""
    random_hex = uuid.uuid4().hex[:6].upper()
    return f"VKU-CARE-{random_hex}"


@router.post(
    "",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Book Confidential Counseling Appointment",
    description="Schedules a 1-on-1 confidential counseling session at VKU Room A104 and returns a tracking reference code.",
)
def create_appointment(
    payload: AppointmentCreateRequest,
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    """Creates a new appointment booking record."""
    # Verify conversation exists if an ID was passed
    if payload.conversation_id:
        conv = db.query(Conversation).filter_by(id=payload.conversation_id).first()
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conversation '{payload.conversation_id}' does not exist.",
            )

    # Validate appointment date is not in the past
    if payload.preferred_date < date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Preferred consultation date cannot be in the past.",
        )

    # Generate unique ref code
    ref_code = generate_ref_code()
    while db.query(Appointment).filter_by(ref_code=ref_code).first() is not None:
        ref_code = generate_ref_code()

    appointment = Appointment(
        ref_code=ref_code,
        conversation_id=payload.conversation_id,
        student_name=payload.student_name.strip(),
        contact=payload.contact.strip(),
        preferred_date=payload.preferred_date,
        time_slot=payload.time_slot,
        status="Pending",
    )

    try:
        db.add(appointment)
        db.commit()
        db.refresh(appointment)

        return AppointmentResponse(
            id=appointment.id,
            ref_code=appointment.ref_code,
            conversation_id=appointment.conversation_id,
            student_name=appointment.student_name,
            contact=appointment.contact,
            preferred_date=appointment.preferred_date.isoformat(),
            time_slot=appointment.time_slot,
            status=appointment.status,
            created_at=appointment.created_at.isoformat() if appointment.created_at else None,
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to book appointment: {str(e)}",
        )


@router.get(
    "/{ref_code}",
    response_model=AppointmentResponse,
    summary="Track Appointment by Reference Code",
    description="Retrieves the current status and booking details of an appointment using its ref code.",
)
def get_appointment_by_ref(
    ref_code: str,
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    """Looks up appointment details by unique tracking code."""
    app = db.query(Appointment).filter_by(ref_code=ref_code.strip().upper()).first()
    if not app:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment with reference code '{ref_code}' not found.",
        )

    return AppointmentResponse(
        id=app.id,
        ref_code=app.ref_code,
        conversation_id=app.conversation_id,
        student_name=app.student_name,
        contact=app.contact,
        preferred_date=app.preferred_date.isoformat() if app.preferred_date else "",
        time_slot=app.time_slot,
        status=app.status,
        created_at=app.created_at.isoformat() if app.created_at else None,
    )


@router.get(
    "",
    response_model=List[AppointmentResponse],
    summary="List Appointments",
    description="Retrieves appointments, optionally filtered by conversation_id.",
)
def list_appointments(
    conversation_id: Optional[str] = Query(None, description="Filter by conversation ID"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[AppointmentResponse]:
    """Lists appointments with optional filter."""
    query = db.query(Appointment)
    if conversation_id:
        query = query.filter_by(conversation_id=conversation_id)

    appointments = query.order_by(Appointment.created_at.desc()).limit(limit).all()

    return [
        AppointmentResponse(
            id=a.id,
            ref_code=a.ref_code,
            conversation_id=a.conversation_id,
            student_name=a.student_name,
            contact=a.contact,
            preferred_date=a.preferred_date.isoformat() if a.preferred_date else "",
            time_slot=a.time_slot,
            status=a.status,
            created_at=a.created_at.isoformat() if a.created_at else None,
        )
        for a in appointments
    ]
