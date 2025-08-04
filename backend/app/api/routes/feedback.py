from typing import Any
import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.models import (
    PatientVisit, PatientVisitCreate, PatientVisitPublic,
    VisitOutcomes, VisitOutcomesCreate, VisitOutcomesPublic,
    QuestionResponse, QuestionResponseCreate, QuestionResponsePublic,
    YesNoResponse, YesNoResponseCreate, YesNoResponsePublic,
    RatingResponse, RatingResponseCreate, RatingResponsePublic,
    FreeFormResponse, FreeFormResponseCreate, FreeFormResponsePublic,
    Question, QuestionTypeEnum,
    ResponseType,
    SurveyCampaign,
    Message
)
from pydantic import BaseModel

router = APIRouter(tags=["feedback"])


class FeedbackSubmission(BaseModel):
    question_id: uuid.UUID
    visit_id: uuid.UUID
    response_type: str
    response_value: Any


@router.post("/visits/", response_model=PatientVisitPublic)
def create_visit(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_in: PatientVisitCreate,
) -> Any:
    """
    Create new patient visit.
    """
    # Verify current user is a doctor
    if not current_user.user_type or current_user.user_type.name != "doctor":
        raise HTTPException(
            status_code=403,
            detail="Only doctors can create patient visits"
        )
    
    # Ensure doctor_id matches current user
    visit_in.doctor_id = current_user.id
    
    visit = crud.create_patient_visit(session=session, visit_in=visit_in)
    return visit


@router.get("/visits/", response_model=list[dict])
def read_visits(
    session: SessionDep,
    current_user: CurrentUser,
    patient_id: uuid.UUID | None = None,
) -> Any:
    """
    Retrieve patient visits with feedback status.
    """
    if patient_id:
        # Check if user has permission to view these visits
        if not current_user.is_superuser and current_user.id != patient_id:
            # Also allow doctors to view their patients' visits
            if not current_user.user_type or current_user.user_type.name != "doctor":
                raise HTTPException(
                    status_code=403,
                    detail="Not enough permissions"
                )
        visits = crud.get_patient_visits(session=session, patient_id=patient_id)
    else:
        # Return current user's visits
        visits = crud.get_patient_visits(session=session, patient_id=current_user.id)
    
    # For tracking feedback completion, we'll check each visit individually
    
    # Add feedback status to each visit
    result = []
    for visit in visits:
        # Count feedback responses for this visit
        feedback_count = session.exec(
            select(QuestionResponse).where(
                QuestionResponse.patient_visit_id == visit.id,
                QuestionResponse.user_id == current_user.id
            )
        ).all()
        
        # Check if all questions have been answered based on the visit's campaign
        has_feedback = False
        total_questions = 0
        
        if visit.campaign_id:
            # Get questions for this visit's campaign
            campaign_questions = session.exec(
                select(Question).where(
                    Question.survey_campaign_id == visit.campaign_id
                )
            ).all()
            total_questions = len(campaign_questions)
            has_feedback = len(feedback_count) >= total_questions and total_questions > 0
        else:
            # No campaign assigned, so no feedback needed
            has_feedback = True
        
        visit_dict = {
            "id": visit.id,
            "patient_id": visit.patient_id,
            "doctor_id": visit.doctor_id,
            "visited_at": visit.visited_at,
            "campaign_id": visit.campaign_id,
            "has_feedback": has_feedback,
            "total_questions": total_questions,
            "answered_questions": len(feedback_count)
        }
        
        # Add doctor info if available
        if visit.doctor:
            visit_dict["doctor"] = {
                "id": visit.doctor.id,
                "full_name": visit.doctor.full_name,
                "email": visit.doctor.email
            }
        
        # Add campaign info if available
        if visit.campaign_id:
            campaign = session.get(SurveyCampaign, visit.campaign_id)
            if campaign:
                visit_dict["campaign"] = {
                    "id": campaign.id,
                    "name": campaign.name,
                    "is_active": campaign.is_active
                }
        
        result.append(visit_dict)
    
    return result


@router.post("/visits/{visit_id}/outcomes/", response_model=VisitOutcomesPublic)
def create_visit_outcome(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_id: uuid.UUID,
    outcome_in: VisitOutcomesCreate,
) -> Any:
    """
    Create visit outcome.
    """
    # Verify visit exists
    visit = session.get(PatientVisit, visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    # Verify current user is the doctor for this visit
    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the assigned doctor can add outcomes"
        )
    
    # Set the doctor_id and visit_id
    outcome_in.doctor_id = current_user.id
    outcome_in.patient_visit_id = visit_id
    
    outcome = crud.create_visit_outcome(session=session, outcome_in=outcome_in)
    return outcome


@router.post("/responses/submit/", response_model=dict)
def submit_feedback(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    feedback_in: FeedbackSubmission,
) -> Any:
    """
    Submit patient feedback response.
    """
    # Verify question exists
    question = session.get(Question, feedback_in.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Verify visit exists and user is the patient
    visit = session.get(PatientVisit, feedback_in.visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    if visit.patient_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Can only submit feedback for your own visits"
        )
    
    # Check if feedback already exists for this specific question and visit
    existing_response = session.exec(
        select(QuestionResponse).where(
            QuestionResponse.patient_visit_id == feedback_in.visit_id,
            QuestionResponse.user_id == current_user.id,
            QuestionResponse.question_id == feedback_in.question_id
        )
    ).first()
    
    if existing_response:
        raise HTTPException(
            status_code=400,
            detail="Feedback has already been submitted for this question"
        )
    
    # Create the appropriate response type
    # Note: The schema has a flaw - concrete_response_type_id has FK to responsetype table
    # but we need to store the actual response ID. We'll need to work around this.
    
    # First, ensure we have ResponseType entries for each type
    response_type = session.exec(
        select(ResponseType).where(ResponseType.name == feedback_in.response_type)
    ).first()
    
    if not response_type:
        response_type = ResponseType(name=feedback_in.response_type)
        session.add(response_type)
        session.commit()
        session.refresh(response_type)
    
    # Create the actual response
    if feedback_in.response_type == "yes_no":
        response = YesNoResponse(
            entry_text=bool(feedback_in.response_value),
            response_type_id=response_type.id
        )
    elif feedback_in.response_type == "rating":
        response = RatingResponse(
            entry_number=int(feedback_in.response_value),
            response_type_id=response_type.id
        )
    elif feedback_in.response_type == "free_form":
        response = FreeFormResponse(
            entry_text=str(feedback_in.response_value),
            response_type_id=response_type.id
        )
    else:
        raise HTTPException(status_code=400, detail="Invalid response type")
    
    session.add(response)
    session.commit()
    session.refresh(response)
    
    # Create question response linking everything together
    question_response = QuestionResponse(
        question_id=feedback_in.question_id,
        user_id=current_user.id,
        concrete_response_type_id=response_type.id,  # Points to ResponseType table as per FK constraint
        actual_response_id=response.id,  # Store the actual response ID
        patient_visit_id=feedback_in.visit_id,
        submission_time=datetime.utcnow()
    )
    session.add(question_response)
    session.commit()
    
    return {
        "message": "Feedback submitted successfully", 
        "response_id": question_response.id,
        "actual_response_id": response.id,
        "response_type": feedback_in.response_type
    }


@router.get("/responses/visit/{visit_id}", response_model=list[dict])
def read_visit_responses(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_id: uuid.UUID,
) -> Any:
    """
    Get all feedback responses for a visit.
    """
    # Verify visit exists
    visit = session.get(PatientVisit, visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")
    
    # Check permissions
    if not current_user.is_superuser:
        if current_user.id != visit.patient_id and current_user.id != visit.doctor_id:
            raise HTTPException(
                status_code=403,
                detail="Not enough permissions"
            )
    
    responses = crud.get_responses_by_visit(session=session, visit_id=visit_id)
    
    # Format responses with question details
    formatted_responses = []
    for response in responses:
        formatted = {
            "id": response.id,
            "question": {
                "id": response.question.id,
                "name": response.question.name,
                "detail": response.question.detail,
                "type": response.question.question_type.name
            },
            "submission_time": response.submission_time,
            "user_id": response.user_id
        }
        
        # Get the actual response value using actual_response_id
        if response.actual_response_id:
            if response.question.question_type.name == QuestionTypeEnum.YES_NO:
                yes_no = session.get(YesNoResponse, response.actual_response_id)
                formatted["response_value"] = yes_no.entry_text if yes_no else None
            elif response.question.question_type.name == QuestionTypeEnum.RATING:
                rating = session.get(RatingResponse, response.actual_response_id)
                formatted["response_value"] = rating.entry_number if rating else None
            elif response.question.question_type.name == QuestionTypeEnum.FREE_FORM:
                free_form = session.get(FreeFormResponse, response.actual_response_id)
                formatted["response_value"] = free_form.entry_text if free_form else None
        else:
            formatted["response_value"] = None
        
        formatted_responses.append(formatted)
    
    return formatted_responses


@router.get("/responses/my-feedback/", response_model=list[dict])
def read_my_feedback(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Get current user's feedback history.
    """
    responses = crud.get_responses_by_user(session=session, user_id=current_user.id)
    
    # Format responses similar to above
    formatted_responses = []
    for response in responses[skip:skip + limit]:
        formatted = {
            "id": response.id,
            "question": {
                "id": response.question.id,
                "name": response.question.name,
                "detail": response.question.detail,
                "type": response.question.question_type.name,
                "campaign": response.question.survey_campaign.name
            },
            "submission_time": response.submission_time,
            "visit_id": response.patient_visit_id
        }
        
        # Get the actual response value using actual_response_id
        if response.actual_response_id:
            if response.question.question_type.name == QuestionTypeEnum.YES_NO:
                yes_no = session.get(YesNoResponse, response.actual_response_id)
                formatted["response_value"] = yes_no.entry_text if yes_no else None
            elif response.question.question_type.name == QuestionTypeEnum.RATING:
                rating = session.get(RatingResponse, response.actual_response_id)
                formatted["response_value"] = rating.entry_number if rating else None
            elif response.question.question_type.name == QuestionTypeEnum.FREE_FORM:
                free_form = session.get(FreeFormResponse, response.actual_response_id)
                formatted["response_value"] = free_form.entry_text if free_form else None
        else:
            formatted["response_value"] = None
        
        formatted_responses.append(formatted)
    
    return formatted_responses