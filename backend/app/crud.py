import uuid
from typing import Any

from sqlmodel import Session, select

from app.core.security import get_password_hash, verify_password
from app.models import (
    Item, ItemCreate, User, UserCreate, UserUpdate,
    Hospital, HospitalCreate,
    SurveyCampaign, SurveyCampaignCreate, SurveyCampaignUpdate,
    Question, QuestionCreate,
    QuestionResponse, QuestionResponseCreate,
    PatientVisit, PatientVisitCreate,
    VisitOutcomes, VisitOutcomesCreate,
    UserType, UserTypeCreate,
    QuestionType, QuestionTypeCreate,
    Strategy, StrategyCreate,
    StrategyType, StrategyTypeCreate,
    ResponseType, ResponseTypeCreate,
    YesNoResponse, YesNoResponseCreate,
    RatingResponse, RatingResponseCreate,
    FreeFormResponse, FreeFormResponseCreate
)


def create_user(*, session: Session, user_create: UserCreate) -> User:
    db_obj = User.model_validate(
        user_create, update={"hashed_password": get_password_hash(user_create.password)}
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_user(*, session: Session, db_user: User, user_in: UserUpdate) -> Any:
    user_data = user_in.model_dump(exclude_unset=True)
    extra_data = {}
    if "password" in user_data:
        password = user_data["password"]
        hashed_password = get_password_hash(password)
        extra_data["hashed_password"] = hashed_password
    db_user.sqlmodel_update(user_data, update=extra_data)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


def get_user_by_email(*, session: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    session_user = session.exec(statement).first()
    return session_user


def authenticate(*, session: Session, email: str, password: str) -> User | None:
    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        return None
    if not verify_password(password, db_user.hashed_password):
        return None
    return db_user


def create_item(*, session: Session, item_in: ItemCreate, owner_id: uuid.UUID) -> Item:
    db_item = Item.model_validate(item_in, update={"owner_id": owner_id})
    session.add(db_item)
    session.commit()
    session.refresh(db_item)
    return db_item


# Patient Feedback System CRUD Operations

# Hospital CRUD
def create_hospital(*, session: Session, hospital_in: HospitalCreate) -> Hospital:
    db_hospital = Hospital.model_validate(hospital_in)
    session.add(db_hospital)
    session.commit()
    session.refresh(db_hospital)
    return db_hospital


def get_hospital(*, session: Session, hospital_id: uuid.UUID) -> Hospital | None:
    return session.get(Hospital, hospital_id)


def get_hospitals(*, session: Session, skip: int = 0, limit: int = 100) -> list[Hospital]:
    statement = select(Hospital).offset(skip).limit(limit)
    return list(session.exec(statement).all())


# Survey Campaign CRUD
def create_survey_campaign(*, session: Session, campaign_in: SurveyCampaignCreate) -> SurveyCampaign:
    db_campaign = SurveyCampaign.model_validate(campaign_in)
    session.add(db_campaign)
    session.commit()
    session.refresh(db_campaign)
    return db_campaign


def get_survey_campaign(*, session: Session, campaign_id: uuid.UUID) -> SurveyCampaign | None:
    return session.get(SurveyCampaign, campaign_id)


def get_active_campaigns_by_hospital(*, session: Session, hospital_id: uuid.UUID) -> list[SurveyCampaign]:
    statement = select(SurveyCampaign).where(
        SurveyCampaign.hospital_id == hospital_id,
        SurveyCampaign.is_active == True
    )
    return list(session.exec(statement).all())


def update_survey_campaign(
    *, session: Session, db_campaign: SurveyCampaign, campaign_in: SurveyCampaignUpdate
) -> SurveyCampaign:
    campaign_data = campaign_in.model_dump(exclude_unset=True)
    db_campaign.sqlmodel_update(campaign_data)
    session.add(db_campaign)
    session.commit()
    session.refresh(db_campaign)
    return db_campaign


# Question CRUD
def create_question(*, session: Session, question_in: QuestionCreate) -> Question:
    db_question = Question.model_validate(question_in)
    session.add(db_question)
    session.commit()
    session.refresh(db_question)
    return db_question


def get_questions_by_campaign(*, session: Session, campaign_id: uuid.UUID) -> list[Question]:
    statement = select(Question).where(Question.survey_campaign_id == campaign_id)
    return list(session.exec(statement).all())


# Patient Visit CRUD
def create_patient_visit(*, session: Session, visit_in: PatientVisitCreate) -> PatientVisit:
    db_visit = PatientVisit.model_validate(visit_in)
    session.add(db_visit)
    session.commit()
    session.refresh(db_visit)
    return db_visit


def get_patient_visits(*, session: Session, patient_id: uuid.UUID) -> list[PatientVisit]:
    statement = select(PatientVisit).where(PatientVisit.patient_id == patient_id)
    return list(session.exec(statement).all())


# Visit Outcomes CRUD
def create_visit_outcome(*, session: Session, outcome_in: VisitOutcomesCreate) -> VisitOutcomes:
    db_outcome = VisitOutcomes.model_validate(outcome_in)
    session.add(db_outcome)
    session.commit()
    session.refresh(db_outcome)
    return db_outcome


# Question Response CRUD
def create_question_response(*, session: Session, response_in: QuestionResponseCreate) -> QuestionResponse:
    db_response = QuestionResponse.model_validate(response_in)
    session.add(db_response)
    session.commit()
    session.refresh(db_response)
    return db_response


def get_responses_by_visit(*, session: Session, visit_id: uuid.UUID) -> list[QuestionResponse]:
    statement = select(QuestionResponse).where(QuestionResponse.patient_visit_id == visit_id)
    return list(session.exec(statement).all())


def get_responses_by_user(*, session: Session, user_id: uuid.UUID) -> list[QuestionResponse]:
    statement = select(QuestionResponse).where(QuestionResponse.user_id == user_id)
    return list(session.exec(statement).all())


# Response Type specific CRUD
def create_yes_no_response(*, session: Session, response_in: YesNoResponseCreate) -> YesNoResponse:
    db_response = YesNoResponse.model_validate(response_in)
    session.add(db_response)
    session.commit()
    session.refresh(db_response)
    return db_response


def create_rating_response(*, session: Session, response_in: RatingResponseCreate) -> RatingResponse:
    db_response = RatingResponse.model_validate(response_in)
    session.add(db_response)
    session.commit()
    session.refresh(db_response)
    return db_response


def create_free_form_response(*, session: Session, response_in: FreeFormResponseCreate) -> FreeFormResponse:
    db_response = FreeFormResponse.model_validate(response_in)
    session.add(db_response)
    session.commit()
    session.refresh(db_response)
    return db_response


# Helper function to get or create lookup table entries
def get_or_create_user_type(*, session: Session, user_type_in: UserTypeCreate) -> UserType:
    statement = select(UserType).where(UserType.name == user_type_in.name)
    db_type = session.exec(statement).first()
    if not db_type:
        db_type = UserType.model_validate(user_type_in)
        session.add(db_type)
        session.commit()
        session.refresh(db_type)
    return db_type


def get_or_create_question_type(*, session: Session, question_type_in: QuestionTypeCreate) -> QuestionType:
    statement = select(QuestionType).where(QuestionType.name == question_type_in.name)
    db_type = session.exec(statement).first()
    if not db_type:
        db_type = QuestionType.model_validate(question_type_in)
        session.add(db_type)
        session.commit()
        session.refresh(db_type)
    return db_type


def get_or_create_strategy_type(*, session: Session, strategy_type_in: StrategyTypeCreate) -> StrategyType:
    statement = select(StrategyType).where(StrategyType.name == strategy_type_in.name)
    db_type = session.exec(statement).first()
    if not db_type:
        db_type = StrategyType.model_validate(strategy_type_in)
        session.add(db_type)
        session.commit()
        session.refresh(db_type)
    return db_type
