from collections.abc import Generator
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, delete, select

from app.core.config import settings
from app.core.db import engine, init_db
from app.main import app
from app.models import (
    Item, User, Hospital, SurveyCampaign, Strategy, StrategyType,
    Question, QuestionType, PatientVisit, VisitOutcomes,
    QuestionResponse, ResponseType, YesNoResponse, RatingResponse,
    FreeFormResponse, UserType
)
from app.tests.utils.user import authentication_token_from_email, create_random_user
from app.tests.utils.utils import get_superuser_token_headers
from app.tests.utils.hospital import create_random_hospital
from app.tests.utils.campaign import create_test_campaign, create_test_strategy
from app.tests.utils.visit import create_test_visit


@pytest.fixture(scope="session", autouse=True)
def db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        init_db(session)
        yield session
        # Clean up in reverse order of dependencies
        session.execute(delete(QuestionResponse))
        session.execute(delete(YesNoResponse))
        session.execute(delete(RatingResponse))
        session.execute(delete(FreeFormResponse))
        session.execute(delete(ResponseType))
        session.execute(delete(VisitOutcomes))
        session.execute(delete(PatientVisit))
        session.execute(delete(Question))
        session.execute(delete(QuestionType))
        session.execute(delete(SurveyCampaign))
        session.execute(delete(Strategy))
        session.execute(delete(StrategyType))
        session.execute(delete(Item))
        session.execute(delete(User))
        session.execute(delete(Hospital))
        session.execute(delete(UserType))
        session.commit()


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture(scope="module")
def normal_user_token_headers(client: TestClient, db: Session) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db=db
    )


@pytest.fixture
def test_hospital(db: Session) -> Hospital:
    """Create a test hospital."""
    return create_random_hospital(db)


@pytest.fixture
def doctor_user(db: Session, test_hospital: Hospital) -> User:
    """Create a doctor user for testing."""
    # Get or create doctor user type
    doctor_type = db.exec(select(UserType).where(UserType.name == "doctor")).first()
    if not doctor_type:
        doctor_type = UserType(name="doctor")
        db.add(doctor_type)
        db.commit()
        db.refresh(doctor_type)
    
    doctor = create_random_user(db)
    doctor.user_type_id = doctor_type.id
    doctor.hospital_id = test_hospital.id
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return doctor


@pytest.fixture
def patient_user(db: Session, test_hospital: Hospital) -> User:
    """Create a patient user for testing."""
    # Get or create patient user type
    patient_type = db.exec(select(UserType).where(UserType.name == "patient")).first()
    if not patient_type:
        patient_type = UserType(name="patient")
        db.add(patient_type)
        db.commit()
        db.refresh(patient_type)
    
    patient = create_random_user(db)
    patient.user_type_id = patient_type.id
    patient.hospital_id = test_hospital.id
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@pytest.fixture
def doctor_token_headers(client: TestClient, doctor_user: User) -> dict[str, str]:
    """Get authentication headers for a doctor user."""
    return authentication_token_from_email(
        client=client, email=doctor_user.email, db=Session(engine)
    )


@pytest.fixture
def patient_token_headers(client: TestClient, patient_user: User) -> dict[str, str]:
    """Get authentication headers for a patient user."""
    return authentication_token_from_email(
        client=client, email=patient_user.email, db=Session(engine)
    )


@pytest.fixture
def test_campaign(db: Session, test_hospital: Hospital) -> SurveyCampaign:
    """Create a test campaign."""
    strategy = create_test_strategy(db)
    return create_test_campaign(db, test_hospital.id, strategy.id)


@pytest.fixture
def test_visit(db: Session, patient_user: User, doctor_user: User, test_campaign: SurveyCampaign) -> PatientVisit:
    """Create a test patient visit."""
    return create_test_visit(db, patient_user.id, doctor_user.id, test_campaign.id)
