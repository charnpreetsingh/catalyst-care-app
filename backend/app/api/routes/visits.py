from typing import Any
import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.models import (
    PatientVisit,
    PatientVisitCreate,
    PatientVisitPublic,
    VisitOutcomes,
    VisitOutcomesCreate,
    VisitOutcomesPublic,
    User,
    UserType,
    Message
)

router = APIRouter(tags=["visits"])


@router.post("/", response_model=PatientVisitPublic)
def create_patient_visit(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_in: PatientVisitCreate,
    outcome_in: VisitOutcomesCreate | None = None
) -> Any:
    """
    Create a new patient visit. Only doctors can create visits.
    """
    # Check if current user is a doctor
    if not current_user.user_type or current_user.user_type.name != "doctor":
        raise HTTPException(
            status_code=403,
            detail="Only doctors can create patient visits"
        )
    
    # Verify the patient exists and is actually a patient
    patient = session.get(User, visit_in.patient_id)
    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )
    
    if not patient.user_type or patient.user_type.name != "patient":
        raise HTTPException(
            status_code=400,
            detail="Selected user is not a patient"
        )
    
    # If campaign_id is provided, verify it exists and belongs to the doctor's hospital
    if visit_in.campaign_id:
        from app.models import SurveyCampaign
        campaign = session.get(SurveyCampaign, visit_in.campaign_id)
        if not campaign:
            raise HTTPException(
                status_code=404,
                detail="Campaign not found"
            )
        if campaign.hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=403,
                detail="Campaign does not belong to your hospital"
            )
        if not campaign.is_active:
            raise HTTPException(
                status_code=400,
                detail="Campaign is not active"
            )
    
    # Create the visit with the current doctor as the doctor_id
    visit_data = visit_in.model_dump()
    visit_data["doctor_id"] = current_user.id
    visit = crud.create_patient_visit(session=session, visit_in=PatientVisitCreate(**visit_data))
    
    # If outcome details are provided, create them
    if outcome_in:
        outcome_data = outcome_in.model_dump()
        outcome_data["doctor_id"] = current_user.id
        outcome_data["patient_visit_id"] = visit.id
        crud.create_visit_outcome(session=session, outcome_in=VisitOutcomesCreate(**outcome_data))
    
    return visit


@router.get("/my-visits", response_model=list[dict])
def get_my_visits(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100
) -> Any:
    """
    Get visits for the current doctor.
    """
    # Check if current user is a doctor
    if not current_user.user_type or current_user.user_type.name != "doctor":
        raise HTTPException(
            status_code=403,
            detail="Only doctors can view patient visits"
        )
    
    # Get visits where current user is the doctor
    statement = (
        select(PatientVisit)
        .where(PatientVisit.doctor_id == current_user.id)
        .order_by(PatientVisit.visited_at.desc())
        .offset(skip)
        .limit(limit)
    )
    visits = session.exec(statement).all()
    
    # Format the response with patient details and outcomes
    result = []
    for visit in visits:
        # Get patient details
        patient = session.get(User, visit.patient_id)
        
        # Get visit outcomes
        outcome_statement = select(VisitOutcomes).where(VisitOutcomes.patient_visit_id == visit.id)
        outcome = session.exec(outcome_statement).first()
        
        visit_data = {
            "id": visit.id,
            "visited_at": visit.visited_at,
            "campaign_id": visit.campaign_id,
            "patient": {
                "id": patient.id,
                "full_name": patient.full_name,
                "email": patient.email
            } if patient else None,
            "outcome": {
                "id": outcome.id,
                "diagnosis": outcome.diagnosis,
                "detail": outcome.detail
            } if outcome else None
        }
        
        # Add campaign info if available
        if visit.campaign_id:
            from app.models import SurveyCampaign
            campaign = session.get(SurveyCampaign, visit.campaign_id)
            if campaign:
                visit_data["campaign"] = {
                    "id": campaign.id,
                    "name": campaign.name,
                    "is_active": campaign.is_active
                }
        result.append(visit_data)
    
    return result


@router.get("/{visit_id}", response_model=dict)
def get_visit_details(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_id: uuid.UUID
) -> Any:
    """
    Get details of a specific visit.
    """
    # Get the visit
    visit = session.get(PatientVisit, visit_id)
    if not visit:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )
    
    # Check if current user is the doctor for this visit
    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own patient visits"
        )
    
    # Get patient details
    patient = session.get(User, visit.patient_id)
    
    # Get visit outcomes
    outcome_statement = select(VisitOutcomes).where(VisitOutcomes.patient_visit_id == visit.id)
    outcome = session.exec(outcome_statement).first()
    
    result = {
        "id": visit.id,
        "visited_at": visit.visited_at,
        "campaign_id": visit.campaign_id,
        "patient": {
            "id": patient.id,
            "full_name": patient.full_name,
            "email": patient.email,
            "hospital": patient.hospital
        } if patient else None,
        "outcome": {
            "id": outcome.id,
            "diagnosis": outcome.diagnosis,
            "detail": outcome.detail
        } if outcome else None
    }
    
    # Add campaign info if available
    if visit.campaign_id:
        from app.models import SurveyCampaign
        campaign = session.get(SurveyCampaign, visit.campaign_id)
        if campaign:
            result["campaign"] = {
                "id": campaign.id,
                "name": campaign.name,
                "is_active": campaign.is_active
            }
    
    return result


@router.put("/{visit_id}/outcome", response_model=VisitOutcomesPublic)
def update_visit_outcome(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_id: uuid.UUID,
    outcome_in: VisitOutcomesCreate
) -> Any:
    """
    Update or create outcome for a visit.
    """
    # Get the visit
    visit = session.get(PatientVisit, visit_id)
    if not visit:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )
    
    # Check if current user is the doctor for this visit
    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only update outcomes for your own patient visits"
        )
    
    # Check if outcome already exists
    outcome_statement = select(VisitOutcomes).where(VisitOutcomes.patient_visit_id == visit.id)
    existing_outcome = session.exec(outcome_statement).first()
    
    if existing_outcome:
        # Update existing outcome
        outcome_data = outcome_in.model_dump(exclude_unset=True)
        for key, value in outcome_data.items():
            setattr(existing_outcome, key, value)
        session.add(existing_outcome)
        session.commit()
        session.refresh(existing_outcome)
        return existing_outcome
    else:
        # Create new outcome
        outcome_data = outcome_in.model_dump()
        outcome_data["doctor_id"] = current_user.id
        outcome_data["patient_visit_id"] = visit.id
        return crud.create_visit_outcome(session=session, outcome_in=VisitOutcomesCreate(**outcome_data))


@router.patch("/{visit_id}/campaign", response_model=Message)
def update_visit_campaign(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    visit_id: uuid.UUID,
    campaign_id: uuid.UUID | None = None
) -> Any:
    """
    Update or remove campaign assignment for a visit.
    """
    # Get the visit
    visit = session.get(PatientVisit, visit_id)
    if not visit:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )
    
    # Check if current user is the doctor for this visit
    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only update campaigns for your own patient visits"
        )
    
    # If campaign_id is provided, verify it
    if campaign_id:
        from app.models import SurveyCampaign
        campaign = session.get(SurveyCampaign, campaign_id)
        if not campaign:
            raise HTTPException(
                status_code=404,
                detail="Campaign not found"
            )
        if campaign.hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=403,
                detail="Campaign does not belong to your hospital"
            )
        if not campaign.is_active:
            raise HTTPException(
                status_code=400,
                detail="Campaign is not active"
            )
    
    # Update the campaign
    visit.campaign_id = campaign_id
    session.add(visit)
    session.commit()
    
    return Message(message="Campaign assignment updated successfully")


@router.get("/patients/list", response_model=list[dict])
def get_patients_list(
    *,
    session: SessionDep,
    current_user: CurrentUser
) -> Any:
    """
    Get list of all patients for creating visits. Only doctors can access this.
    """
    # Check if current user is a doctor
    if not current_user.user_type or current_user.user_type.name != "doctor":
        raise HTTPException(
            status_code=403,
            detail="Only doctors can view patients list"
        )
    
    # Get all users with patient user type
    statement = (
        select(User, UserType)
        .join(UserType)
        .where(UserType.name == "patient")
        .order_by(User.full_name)
    )
    results = session.exec(statement).all()
    
    patients = []
    for user, user_type in results:
        patients.append({
            "id": user.id,
            "full_name": user.full_name or user.email,
            "email": user.email,
            "hospital": {
                "id": user.hospital.id,
                "name": user.hospital.name
            } if user.hospital else None
        })
    
    return patients