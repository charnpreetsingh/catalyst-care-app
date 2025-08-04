from typing import Any
import uuid

from fastapi import APIRouter, HTTPException

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.models import (
    SurveyCampaign, SurveyCampaignCreate, SurveyCampaignUpdate, SurveyCampaignPublic,
    Question, QuestionCreate, QuestionUpdate, QuestionPublic,
    Strategy, StrategyCreate, StrategyPublic, StrategyType,
    QuestionType, QuestionTypePublic,
    Message
)
from sqlmodel import Session, select

router = APIRouter(tags=["surveys"])


@router.post("/strategies/", response_model=StrategyPublic)
def create_strategy(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    strategy_in: StrategyCreate,
) -> Any:
    """
    Create new strategy.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )
    strategy = Strategy.model_validate(strategy_in)
    session.add(strategy)
    session.commit()
    session.refresh(strategy)
    return strategy


@router.post("/campaigns/", response_model=SurveyCampaignPublic)
def create_campaign(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    campaign_in: SurveyCampaignCreate,
) -> Any:
    """
    Create new survey campaign. Only superusers can create campaigns.
    """
    # Check if user is superuser
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can create campaigns"
        )
    
    # If no strategy_id provided, use the default strategy
    if not hasattr(campaign_in, 'strategy_id') or campaign_in.strategy_id is None:
        # Get the default strategy
        default_strategy = session.exec(
            select(Strategy).where(Strategy.name == "Default Random Strategy")
        ).first()
        if default_strategy:
            campaign_in.strategy_id = default_strategy.id
        else:
            # Create default strategy if it doesn't exist
            strategy_type = session.exec(
                select(StrategyType).where(StrategyType.name == "random")
            ).first()
            if strategy_type:
                new_strategy = Strategy(name="Default Random Strategy", strategy_type_id=strategy_type.id)
                session.add(new_strategy)
                session.commit()
                session.refresh(new_strategy)
                campaign_in.strategy_id = new_strategy.id
            else:
                raise HTTPException(
                    status_code=500,
                    detail="No default strategy available. Please run seed script."
                )
    
    campaign = crud.create_survey_campaign(session=session, campaign_in=campaign_in)
    return campaign


@router.get("/campaigns/", response_model=list[SurveyCampaignPublic])
def read_campaigns(
    session: SessionDep,
    current_user: CurrentUser,
    hospital_id: uuid.UUID | None = None,
    active_only: bool = True,
) -> Any:
    """
    Retrieve survey campaigns.
    """
    if current_user.is_superuser:
        # Superusers can see all campaigns
        query = select(SurveyCampaign)
        if hospital_id:
            query = query.where(SurveyCampaign.hospital_id == hospital_id)
        if active_only:
            query = query.where(SurveyCampaign.is_active == True)
        campaigns = session.exec(query).all()
    else:
        # Regular users can only see campaigns for their hospital
        if not current_user.hospital_id:
            return []
        query = select(SurveyCampaign).where(
            SurveyCampaign.hospital_id == current_user.hospital_id
        )
        if active_only:
            query = query.where(SurveyCampaign.is_active == True)
        campaigns = session.exec(query).all()
    
    return campaigns


@router.get("/campaigns/{campaign_id}", response_model=SurveyCampaignPublic)
def read_campaign(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    campaign_id: uuid.UUID,
) -> Any:
    """
    Get campaign by ID.
    """
    campaign = crud.get_survey_campaign(session=session, campaign_id=campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Check permissions
    if not current_user.is_superuser and current_user.hospital_id != campaign.hospital_id:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )
    
    return campaign


@router.patch("/campaigns/{campaign_id}", response_model=SurveyCampaignPublic)
def update_campaign(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    campaign_id: uuid.UUID,
    campaign_in: SurveyCampaignUpdate,
) -> Any:
    """
    Update campaign. Only superusers can update campaigns.
    """
    campaign = crud.get_survey_campaign(session=session, campaign_id=campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Check if user is superuser
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can update campaigns"
        )
    
    campaign = crud.update_survey_campaign(
        session=session, db_campaign=campaign, campaign_in=campaign_in
    )
    return campaign


@router.post("/campaigns/{campaign_id}/questions/", response_model=QuestionPublic)
def create_question(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    campaign_id: uuid.UUID,
    question_in: QuestionCreate,
) -> Any:
    """
    Create new question for a campaign. Only superusers can create questions.
    """
    # Verify campaign exists
    campaign = crud.get_survey_campaign(session=session, campaign_id=campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Check if user is superuser
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can create questions"
        )
    
    # Ensure campaign_id matches
    question_in.survey_campaign_id = campaign_id
    question = crud.create_question(session=session, question_in=question_in)
    return question


@router.get("/campaigns/{campaign_id}/questions/", response_model=list[dict])
def read_campaign_questions(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    campaign_id: uuid.UUID,
) -> Any:
    """
    Get all questions for a campaign.
    """
    # Verify campaign exists and user has permission
    campaign = crud.get_survey_campaign(session=session, campaign_id=campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    questions = crud.get_questions_by_campaign(session=session, campaign_id=campaign_id)
    
    # Include question type information
    result = []
    for question in questions:
        question_type = session.get(QuestionType, question.question_type_id)
        result.append({
            "id": question.id,
            "name": question.name,
            "detail": question.detail,
            "survey_campaign_id": question.survey_campaign_id,
            "question_type_id": question.question_type_id,
            "question_type": {
                "id": question_type.id,
                "name": question_type.name
            } if question_type else None
        })
    
    return result


@router.get("/question-types/", response_model=list[QuestionTypePublic])
def read_question_types(
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> Any:
    """
    Get all available question types.
    """
    statement = select(QuestionType)
    question_types = session.exec(statement).all()
    return question_types


@router.put("/questions/{question_id}", response_model=QuestionPublic)
def update_question(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    question_id: uuid.UUID,
    question_in: QuestionUpdate,
) -> Any:
    """
    Update a question. Only superusers can update questions.
    """
    # Get the question
    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Check if user is superuser
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can update questions"
        )
    
    # Update the question
    question_data = question_in.model_dump(exclude_unset=True)
    for key, value in question_data.items():
        setattr(question, key, value)
    
    session.add(question)
    session.commit()
    session.refresh(question)
    
    return question


@router.delete("/questions/{question_id}")
def delete_question(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    question_id: uuid.UUID,
) -> Any:
    """
    Delete a question. Only superusers can delete questions.
    """
    # Get the question
    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Check if user is superuser
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can delete questions"
        )
    
    # Delete the question
    session.delete(question)
    session.commit()
    
    return Message(message="Question deleted successfully")