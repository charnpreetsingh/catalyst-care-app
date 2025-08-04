from sqlmodel import Session
from app.models import Hospital, HospitalCreate
from app.tests.utils.utils import random_lower_string


def create_random_hospital(db: Session) -> Hospital:
    """Create a random hospital for testing."""
    name = f"Test Hospital {random_lower_string()}"
    hospital = Hospital(name=name)
    db.add(hospital)
    db.commit()
    db.refresh(hospital)
    return hospital


def create_test_hospital(db: Session, name: str) -> Hospital:
    """Create a hospital with a specific name for testing."""
    hospital = Hospital(name=name)
    db.add(hospital)
    db.commit()
    db.refresh(hospital)
    return hospital