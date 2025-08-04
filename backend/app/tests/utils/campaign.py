import uuid
from sqlmodel import Session
from app import crud
from app.models import (
    SurveyCampaign, SurveyCampaignCreate,
    Strategy, StrategyCreate,
    StrategyType, Question, QuestionCreate,
    QuestionType, QuestionTypeEnum
)
from app.tests.utils.utils import random_lower_string


def create_test_strategy_type(db: Session, name: str = "random") -> StrategyType:
    """Create or get a strategy type for testing."""
    from sqlmodel import select
    
    # Check if it already exists
    statement = select(StrategyType).where(StrategyType.name == name)
    existing = db.exec(statement).first()
    if existing:
        return existing
    
    # Create new one
    strategy_type = StrategyType(name=name)
    db.add(strategy_type)
    db.commit()
    db.refresh(strategy_type)
    return strategy_type


def create_test_strategy(db: Session, strategy_type_id: uuid.UUID | None = None) -> Strategy:
    """Create a test strategy."""
    if not strategy_type_id:
        strategy_type = create_test_strategy_type(db)
        strategy_type_id = strategy_type.id
    
    name = f"Test Strategy {random_lower_string()}"
    strategy = Strategy(
        name=name,
        strategy_type_id=strategy_type_id
    )
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy


def create_test_campaign(
    db: Session,
    hospital_id: uuid.UUID,
    strategy_id: uuid.UUID | None = None,
    name: str | None = None,
    is_active: bool = True
) -> SurveyCampaign:
    """Create a test survey campaign."""
    if not strategy_id:
        strategy = create_test_strategy(db)
        strategy_id = strategy.id
    
    if not name:
        name = f"Test Campaign {random_lower_string()}"
    
    campaign = SurveyCampaign(
        name=name,
        hospital_id=hospital_id,
        strategy_id=strategy_id,
        is_active=is_active
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def create_test_question_type(db: Session, name: QuestionTypeEnum) -> QuestionType:
    """Create or get a question type for testing."""
    from sqlmodel import select
    
    # Check if it already exists
    statement = select(QuestionType).where(QuestionType.name == name)
    existing = db.exec(statement).first()
    if existing:
        return existing
    
    # Create new one
    question_type = QuestionType(name=name)
    db.add(question_type)
    db.commit()
    db.refresh(question_type)
    return question_type


def create_test_question(
    db: Session,
    campaign_id: uuid.UUID,
    question_type: QuestionTypeEnum = QuestionTypeEnum.RATING,
    name: str | None = None,
    detail: str | None = None
) -> Question:
    """Create a test question."""
    question_type_obj = create_test_question_type(db, question_type)
    
    if not name:
        name = f"Test Question {random_lower_string()}"
    
    question = Question(
        name=name,
        detail=detail or "Test question detail",
        survey_campaign_id=campaign_id,
        question_type_id=question_type_obj.id
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question