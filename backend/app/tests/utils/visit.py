import uuid
from datetime import datetime
from sqlmodel import Session
from app import crud
from app.models import (
    PatientVisit, PatientVisitCreate,
    VisitOutcomes, VisitOutcomesCreate,
    QuestionResponse, QuestionResponseCreate,
    ResponseType, YesNoResponse, RatingResponse,
    FreeFormResponse, User
)
from app.tests.utils.utils import random_lower_string


def create_test_visit(
    db: Session,
    patient_id: uuid.UUID,
    doctor_id: uuid.UUID,
    campaign_id: uuid.UUID | None = None,
    visited_at: datetime | None = None
) -> PatientVisit:
    """Create a test patient visit."""
    if not visited_at:
        visited_at = datetime.utcnow()
    
    visit_in = PatientVisitCreate(
        patient_id=patient_id,
        doctor_id=doctor_id,
        campaign_id=campaign_id,
        visited_at=visited_at
    )
    return crud.create_patient_visit(session=db, visit_in=visit_in)


def create_test_outcome(
    db: Session,
    visit_id: uuid.UUID,
    doctor_id: uuid.UUID,
    diagnosis: str | None = None,
    detail: str | None = None
) -> VisitOutcomes:
    """Create a test visit outcome."""
    if not diagnosis:
        diagnosis = f"Test Diagnosis {random_lower_string()}"
    if not detail:
        detail = f"Test outcome detail {random_lower_string()}"
    
    outcome_in = VisitOutcomesCreate(
        doctor_id=doctor_id,
        patient_visit_id=visit_id,
        diagnosis=diagnosis,
        detail=detail
    )
    return crud.create_visit_outcome(session=db, outcome_in=outcome_in)


def create_test_response_type(db: Session, name: str) -> ResponseType:
    """Create or get a response type for testing."""
    from sqlmodel import select
    
    # Check if it already exists
    statement = select(ResponseType).where(ResponseType.name == name)
    existing = db.exec(statement).first()
    if existing:
        return existing
    
    # Create new one
    response_type = ResponseType(name=name)
    db.add(response_type)
    db.commit()
    db.refresh(response_type)
    return response_type


def create_test_feedback_response(
    db: Session,
    question_id: uuid.UUID,
    user_id: uuid.UUID,
    visit_id: uuid.UUID,
    response_type: str,
    response_value: any
) -> QuestionResponse:
    """Create a test feedback response."""
    # Create the response type
    response_type_obj = create_test_response_type(db, response_type)
    
    # Create the actual response based on type
    if response_type == "yes_no":
        response = YesNoResponse(
            entry_text=bool(response_value),
            response_type_id=response_type_obj.id
        )
    elif response_type == "rating":
        response = RatingResponse(
            entry_number=int(response_value),
            response_type_id=response_type_obj.id
        )
    elif response_type == "free_form":
        response = FreeFormResponse(
            entry_text=str(response_value),
            response_type_id=response_type_obj.id
        )
    else:
        raise ValueError(f"Invalid response type: {response_type}")
    
    db.add(response)
    db.commit()
    db.refresh(response)
    
    # Create question response
    question_response = QuestionResponse(
        question_id=question_id,
        user_id=user_id,
        concrete_response_type_id=response_type_obj.id,
        actual_response_id=response.id,
        patient_visit_id=visit_id,
        submission_time=datetime.utcnow()
    )
    db.add(question_response)
    db.commit()
    db.refresh(question_response)
    
    return question_response