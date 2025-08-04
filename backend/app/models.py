import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import EmailStr
from sqlmodel import Field, Relationship, SQLModel


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=40)
    user_type_id: uuid.UUID | None = Field(default=None)
    hospital_id: uuid.UUID | None = Field(default=None)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=40)
    user_type_id: uuid.UUID | None = Field(default=None)
    hospital_id: uuid.UUID | None = Field(default=None)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=40)
    new_password: str = Field(min_length=8, max_length=40)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    # Patient feedback system relationships
    user_type_id: uuid.UUID | None = Field(default=None, foreign_key="usertype.id")
    hospital_id: uuid.UUID | None = Field(default=None, foreign_key="hospital.id")
    user_type: Optional["UserType"] = Relationship(back_populates="users")
    hospital: Optional["Hospital"] = Relationship(back_populates="users")
    visits_as_patient: list["PatientVisit"] = Relationship(
        back_populates="patient",
        sa_relationship_kwargs={"foreign_keys": "[PatientVisit.patient_id]"}
    )
    visits_as_doctor: list["PatientVisit"] = Relationship(
        back_populates="doctor",
        sa_relationship_kwargs={"foreign_keys": "[PatientVisit.doctor_id]"}
    )
    visit_outcomes: list["VisitOutcomes"] = Relationship(back_populates="doctor")
    question_responses: list["QuestionResponse"] = Relationship(back_populates="user")


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID
    user_type: Optional["UserTypePublic"] = None
    hospital: Optional["HospitalPublic"] = None


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=40)


# Patient Feedback System Models

# Enums
class StrategyTypeEnum(str, Enum):
    RANDOM = "random"
    AI = "AI"
    TOP10 = "top10"


class QuestionTypeEnum(str, Enum):
    RATING = "rating"
    YES_NO = "yes_no"
    TEMPLATED = "templated"
    FREE_FORM = "free_form"


# UserType Models
class UserTypeBase(SQLModel):
    name: str = Field(max_length=50)


class UserType(UserTypeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    users: list["User"] = Relationship(back_populates="user_type")


class UserTypeCreate(UserTypeBase):
    pass


class UserTypePublic(UserTypeBase):
    id: uuid.UUID




# Hospital Models
class HospitalBase(SQLModel):
    name: str = Field(max_length=255)


class Hospital(HospitalBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    users: list["User"] = Relationship(back_populates="hospital")
    survey_campaigns: list["SurveyCampaign"] = Relationship(back_populates="hospital")


class HospitalCreate(HospitalBase):
    pass


class HospitalPublic(HospitalBase):
    id: uuid.UUID


# Strategy Type Models
class StrategyTypeBase(SQLModel):
    name: StrategyTypeEnum


class StrategyType(StrategyTypeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    strategies: list["Strategy"] = Relationship(back_populates="strategy_type")


class StrategyTypeCreate(StrategyTypeBase):
    pass


class StrategyTypePublic(StrategyTypeBase):
    id: uuid.UUID


# Strategy Models
class StrategyBase(SQLModel):
    name: str = Field(max_length=255)


class Strategy(StrategyBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    strategy_type_id: uuid.UUID = Field(foreign_key="strategytype.id")
    strategy_type: StrategyType | None = Relationship(back_populates="strategies")
    survey_campaigns: list["SurveyCampaign"] = Relationship(back_populates="strategy")


class StrategyCreate(StrategyBase):
    strategy_type_id: uuid.UUID


class StrategyPublic(StrategyBase):
    id: uuid.UUID
    strategy_type_id: uuid.UUID


# Survey Campaign Models
class SurveyCampaignBase(SQLModel):
    name: str = Field(max_length=255)
    is_active: bool = True


class SurveyCampaign(SurveyCampaignBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    strategy_id: uuid.UUID = Field(foreign_key="strategy.id")
    hospital_id: uuid.UUID = Field(foreign_key="hospital.id")
    strategy: Strategy | None = Relationship(back_populates="survey_campaigns")
    hospital: Hospital | None = Relationship(back_populates="survey_campaigns")
    questions: list["Question"] = Relationship(back_populates="survey_campaign")
    patient_visits: list["PatientVisit"] = Relationship(back_populates="campaign")


class SurveyCampaignCreate(SurveyCampaignBase):
    strategy_id: uuid.UUID | None = Field(default=None)
    hospital_id: uuid.UUID


class SurveyCampaignUpdate(SurveyCampaignBase):
    name: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None
    strategy_id: uuid.UUID | None = None


class SurveyCampaignPublic(SurveyCampaignBase):
    id: uuid.UUID
    strategy_id: uuid.UUID
    hospital_id: uuid.UUID


# Question Type Models
class QuestionTypeBase(SQLModel):
    name: QuestionTypeEnum


class QuestionType(QuestionTypeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    questions: list["Question"] = Relationship(back_populates="question_type")


class QuestionTypeCreate(QuestionTypeBase):
    pass


class QuestionTypePublic(QuestionTypeBase):
    id: uuid.UUID


# Question Models
class QuestionBase(SQLModel):
    name: str = Field(max_length=255)
    detail: str | None = Field(default=None, max_length=1000)


class Question(QuestionBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    survey_campaign_id: uuid.UUID = Field(foreign_key="surveycampaign.id")
    question_type_id: uuid.UUID = Field(foreign_key="questiontype.id")
    survey_campaign: SurveyCampaign | None = Relationship(back_populates="questions")
    question_type: QuestionType | None = Relationship(back_populates="questions")
    question_responses: list["QuestionResponse"] = Relationship(back_populates="question")


class QuestionCreate(QuestionBase):
    survey_campaign_id: uuid.UUID
    question_type_id: uuid.UUID


class QuestionUpdate(SQLModel):
    name: str | None = Field(default=None, max_length=255)
    detail: str | None = Field(default=None)
    question_type_id: uuid.UUID | None = Field(default=None)


class QuestionPublic(QuestionBase):
    id: uuid.UUID
    survey_campaign_id: uuid.UUID
    question_type_id: uuid.UUID


# Response Type Models
class ResponseTypeBase(SQLModel):
    name: str = Field(max_length=50)


class ResponseType(ResponseTypeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    yes_no_responses: list["YesNoResponse"] = Relationship(back_populates="response_type")
    rating_responses: list["RatingResponse"] = Relationship(back_populates="response_type")
    free_form_responses: list["FreeFormResponse"] = Relationship(back_populates="response_type")


class ResponseTypeCreate(ResponseTypeBase):
    pass


class ResponseTypePublic(ResponseTypeBase):
    id: uuid.UUID


# Yes/No Response Models
class YesNoResponseBase(SQLModel):
    entry_text: bool


class YesNoResponse(YesNoResponseBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    response_type_id: uuid.UUID = Field(foreign_key="responsetype.id")
    response_type: ResponseType | None = Relationship(back_populates="yes_no_responses")


class YesNoResponseCreate(YesNoResponseBase):
    response_type_id: uuid.UUID


class YesNoResponsePublic(YesNoResponseBase):
    id: uuid.UUID
    response_type_id: uuid.UUID


# Rating Response Models
class RatingResponseBase(SQLModel):
    entry_number: int = Field(ge=1, le=10)


class RatingResponse(RatingResponseBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    response_type_id: uuid.UUID = Field(foreign_key="responsetype.id")
    response_type: ResponseType | None = Relationship(back_populates="rating_responses")


class RatingResponseCreate(RatingResponseBase):
    response_type_id: uuid.UUID


class RatingResponsePublic(RatingResponseBase):
    id: uuid.UUID
    response_type_id: uuid.UUID


# Free Form Response Models
class FreeFormResponseBase(SQLModel):
    entry_text: str = Field(max_length=5000)


class FreeFormResponse(FreeFormResponseBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    response_type_id: uuid.UUID = Field(foreign_key="responsetype.id")
    response_type: ResponseType | None = Relationship(back_populates="free_form_responses")


class FreeFormResponseCreate(FreeFormResponseBase):
    response_type_id: uuid.UUID


class FreeFormResponsePublic(FreeFormResponseBase):
    id: uuid.UUID
    response_type_id: uuid.UUID


# Patient Visit Models
class PatientVisitBase(SQLModel):
    visited_at: datetime = Field(default_factory=datetime.utcnow)


class PatientVisit(PatientVisitBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    patient_id: uuid.UUID = Field(foreign_key="user.id")
    doctor_id: uuid.UUID = Field(foreign_key="user.id")
    campaign_id: uuid.UUID | None = Field(default=None, foreign_key="surveycampaign.id")
    patient: User | None = Relationship(
        back_populates="visits_as_patient",
        sa_relationship_kwargs={"foreign_keys": "[PatientVisit.patient_id]"}
    )
    doctor: User | None = Relationship(
        back_populates="visits_as_doctor",
        sa_relationship_kwargs={"foreign_keys": "[PatientVisit.doctor_id]"}
    )
    campaign: Optional["SurveyCampaign"] = Relationship(back_populates="patient_visits")
    visit_outcomes: list["VisitOutcomes"] = Relationship(back_populates="patient_visit")
    question_responses: list["QuestionResponse"] = Relationship(back_populates="patient_visit")


class PatientVisitCreate(PatientVisitBase):
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    campaign_id: uuid.UUID | None = Field(default=None)


class PatientVisitPublic(PatientVisitBase):
    id: uuid.UUID
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    campaign_id: uuid.UUID | None = None


# Visit Outcomes Models
class VisitOutcomesBase(SQLModel):
    detail: str | None = Field(default=None, max_length=1000)
    diagnosis: str | None = Field(default=None, max_length=500)


class VisitOutcomes(VisitOutcomesBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    doctor_id: uuid.UUID = Field(foreign_key="user.id")
    patient_visit_id: uuid.UUID = Field(foreign_key="patientvisit.id")
    doctor: User | None = Relationship(back_populates="visit_outcomes")
    patient_visit: PatientVisit | None = Relationship(back_populates="visit_outcomes")


class VisitOutcomesCreate(VisitOutcomesBase):
    doctor_id: uuid.UUID
    patient_visit_id: uuid.UUID


class VisitOutcomesPublic(VisitOutcomesBase):
    id: uuid.UUID
    doctor_id: uuid.UUID
    patient_visit_id: uuid.UUID


# Question Response Models
class QuestionResponseBase(SQLModel):
    submission_time: datetime = Field(default_factory=datetime.utcnow)


class QuestionResponse(QuestionResponseBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    question_id: uuid.UUID = Field(foreign_key="question.id")
    user_id: uuid.UUID = Field(foreign_key="user.id")
    concrete_response_type_id: uuid.UUID = Field(foreign_key="responsetype.id")
    patient_visit_id: uuid.UUID = Field(foreign_key="patientvisit.id")
    actual_response_id: uuid.UUID | None = Field(default=None)  # Stores the actual response ID (YesNo/Rating/FreeForm)
    question: Question | None = Relationship(back_populates="question_responses")
    user: User | None = Relationship(back_populates="question_responses")
    patient_visit: PatientVisit | None = Relationship(back_populates="question_responses")


class QuestionResponseCreate(QuestionResponseBase):
    question_id: uuid.UUID
    user_id: uuid.UUID
    concrete_response_type_id: uuid.UUID
    patient_visit_id: uuid.UUID


class QuestionResponsePublic(QuestionResponseBase):
    id: uuid.UUID
    question_id: uuid.UUID
    user_id: uuid.UUID
    concrete_response_type_id: uuid.UUID
    patient_visit_id: uuid.UUID
