import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import SurveyCampaign, Question, QuestionTypeEnum
from app.tests.utils.campaign import (
    create_test_campaign, create_test_strategy,
    create_test_question, create_test_question_type
)


def test_create_campaign(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_hospital,
    db: Session
) -> None:
    """Test creating a new campaign as superuser."""
    # Create a strategy first
    strategy = create_test_strategy(db)
    
    data = {
        "name": "Test Campaign",
        "hospital_id": str(test_hospital.id),
        "strategy_id": str(strategy.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["hospital_id"] == data["hospital_id"]
    assert content["is_active"] == data["is_active"]
    assert "id" in content
    assert "strategy_id" in content


def test_create_campaign_with_strategy(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_hospital,
    db: Session
) -> None:
    """Test creating a campaign with a specific strategy."""
    strategy = create_test_strategy(db)
    data = {
        "name": "Test Campaign with Strategy",
        "hospital_id": str(test_hospital.id),
        "strategy_id": str(strategy.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["strategy_id"] == data["strategy_id"]


def test_create_campaign_doctor(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    test_hospital,
    db: Session
) -> None:
    """Test that doctors cannot create campaigns (only admins can)."""
    # Create a strategy first
    strategy = create_test_strategy(db)
    data = {
        "name": "Doctor's Campaign",
        "hospital_id": str(test_hospital.id),
        "strategy_id": str(strategy.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 403
    assert "Only administrators can create campaigns" in response.json()["detail"]


def test_create_campaign_wrong_hospital(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    db: Session
) -> None:
    """Test that doctors cannot create campaigns for other hospitals."""
    from app.tests.utils.hospital import create_random_hospital
    other_hospital = create_random_hospital(db)
    
    data = {
        "name": "Unauthorized Campaign",
        "hospital_id": str(other_hospital.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 403


def test_read_campaigns(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_hospital,
    db: Session
) -> None:
    """Test reading campaigns."""
    # Create test campaigns
    campaign1 = create_test_campaign(db, test_hospital.id, name="Active Campaign")
    campaign2 = create_test_campaign(db, test_hospital.id, name="Inactive Campaign", is_active=False)
    
    # Test reading all campaigns
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=superuser_token_headers,
        params={"active_only": False}
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) >= 2
    
    # Test reading only active campaigns
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=superuser_token_headers,
        params={"active_only": True}
    )
    assert response.status_code == 200
    content = response.json()
    active_names = [c["name"] for c in content]
    assert "Active Campaign" in active_names
    assert "Inactive Campaign" not in active_names


def test_read_campaign_by_id(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_campaign
) -> None:
    """Test reading a specific campaign."""
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/{test_campaign.id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["id"] == str(test_campaign.id)
    assert content["name"] == test_campaign.name


def test_update_campaign(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_campaign
) -> None:
    """Test updating a campaign."""
    data = {
        "name": "Updated Campaign Name",
        "is_active": False
    }
    response = client.patch(
        f"{settings.API_V1_STR}/surveys/campaigns/{test_campaign.id}",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["is_active"] == data["is_active"]


def test_create_question(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_campaign,
    db: Session
) -> None:
    """Test creating a question for a campaign."""
    # Create question type
    question_type = create_test_question_type(db, QuestionTypeEnum.RATING)
    
    data = {
        "name": "How was your experience?",
        "detail": "Rate from 1-10",
        "survey_campaign_id": str(test_campaign.id),
        "question_type_id": str(question_type.id)
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/{test_campaign.id}/questions/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["detail"] == data["detail"]
    assert content["survey_campaign_id"] == str(test_campaign.id)


def test_read_campaign_questions(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_campaign,
    db: Session
) -> None:
    """Test reading questions for a campaign."""
    # Create test questions
    q1 = create_test_question(db, test_campaign.id, QuestionTypeEnum.RATING, "Question 1")
    q2 = create_test_question(db, test_campaign.id, QuestionTypeEnum.YES_NO, "Question 2")
    q3 = create_test_question(db, test_campaign.id, QuestionTypeEnum.FREE_FORM, "Question 3")
    
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/{test_campaign.id}/questions/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) == 3
    
    # Check that question types are included
    for question in content:
        assert "question_type" in question
        assert "name" in question["question_type"]
        assert question["question_type"]["name"] in ["rating", "yes_no", "free_form"]


def test_update_question(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_campaign,
    db: Session
) -> None:
    """Test updating a question."""
    question = create_test_question(db, test_campaign.id)
    
    data = {
        "name": "Updated Question",
        "detail": "Updated detail"
    }
    response = client.put(
        f"{settings.API_V1_STR}/surveys/questions/{question.id}",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["detail"] == data["detail"]


def test_delete_question(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    test_campaign,
    db: Session
) -> None:
    """Test deleting a question."""
    question = create_test_question(db, test_campaign.id)
    
    response = client.delete(
        f"{settings.API_V1_STR}/surveys/questions/{question.id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Question deleted successfully"


def test_read_question_types(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    db: Session
) -> None:
    """Test reading available question types."""
    # Ensure question types exist
    for qt in QuestionTypeEnum:
        create_test_question_type(db, qt)
    
    response = client.get(
        f"{settings.API_V1_STR}/surveys/question-types/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    
    # Check all expected types are present
    type_names = [qt["name"] for qt in content]
    for expected_type in ["rating", "yes_no", "templated", "free_form"]:
        assert expected_type in type_names


def test_campaign_permissions(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    patient_token_headers: dict[str, str],
    test_campaign,
    db: Session
) -> None:
    """Test campaign permissions for different user types."""
    # Doctors can read campaigns
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    
    # Patients can read campaigns
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=patient_token_headers,
    )
    assert response.status_code == 200
    
    # Patients cannot create campaigns (only admins can)
    strategy = create_test_strategy(db)
    data = {
        "name": "Patient Campaign",
        "hospital_id": str(test_campaign.hospital_id),
        "strategy_id": str(strategy.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=patient_token_headers,
        json=data,
    )
    assert response.status_code == 403
    assert "Only administrators can create campaigns" in response.json()["detail"]
    
    # Patients cannot update campaigns (only admins can)
    response = client.patch(
        f"{settings.API_V1_STR}/surveys/campaigns/{test_campaign.id}",
        headers=patient_token_headers,
        json={"name": "Updated"},
    )
    assert response.status_code == 403
    assert "Only administrators can update campaigns" in response.json()["detail"]