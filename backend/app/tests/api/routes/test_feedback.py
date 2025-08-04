import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import QuestionTypeEnum, QuestionResponse
from app.tests.utils.campaign import create_test_question
from app.tests.utils.visit import create_test_feedback_response


def test_read_patient_visits(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    doctor_user,
    test_campaign,
    db: Session
) -> None:
    """Test patient reading their visits with feedback status."""
    from app.tests.utils.visit import create_test_visit
    
    # Create visits with and without campaign
    visit_with_campaign = create_test_visit(db, patient_user.id, doctor_user.id, test_campaign.id)
    visit_no_campaign = create_test_visit(db, patient_user.id, doctor_user.id)
    
    # Create a question for the campaign
    question = create_test_question(db, test_campaign.id, QuestionTypeEnum.RATING)
    
    response = client.get(
        f"{settings.API_V1_STR}/feedback/visits/",
        headers=patient_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) >= 2
    
    # Check visit with campaign
    visit1_data = next(v for v in content if v["id"] == str(visit_with_campaign.id))
    assert visit1_data["campaign_id"] == str(test_campaign.id)
    assert visit1_data["has_feedback"] == False
    assert visit1_data["total_questions"] == 1
    assert visit1_data["answered_questions"] == 0
    assert "campaign" in visit1_data
    assert visit1_data["campaign"]["name"] == test_campaign.name
    
    # Check visit without campaign
    visit2_data = next(v for v in content if v["id"] == str(visit_no_campaign.id))
    assert visit2_data["campaign_id"] is None
    assert visit2_data["has_feedback"] == True  # No campaign means no feedback needed
    assert visit2_data["total_questions"] == 0


def test_submit_feedback_rating(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test submitting rating feedback."""
    # Create a rating question
    question = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING, "Rate your experience")
    
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": str(test_visit.id),
        "response_type": "rating",
        "response_value": 8
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Feedback submitted successfully"
    assert "response_id" in content
    assert "actual_response_id" in content


def test_submit_feedback_yes_no(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test submitting yes/no feedback."""
    question = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.YES_NO, "Did you have a good experience?")
    
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": str(test_visit.id),
        "response_type": "yes_no",
        "response_value": True
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 200


def test_submit_feedback_free_form(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test submitting free form feedback."""
    question = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.FREE_FORM, "Any comments?")
    
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": str(test_visit.id),
        "response_type": "free_form",
        "response_value": "Great experience, very professional staff!"
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 200


def test_submit_feedback_duplicate(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test submitting duplicate feedback for same question."""
    question = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING)
    
    # First submission
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": str(test_visit.id),
        "response_type": "rating",
        "response_value": 8
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 200
    
    # Duplicate submission
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 400
    assert "Feedback has already been submitted for this question" in response.json()["detail"]


def test_submit_feedback_invalid_question(
    client: TestClient,
    patient_token_headers: dict[str, str],
    test_visit
) -> None:
    """Test submitting feedback for non-existent question."""
    import uuid
    
    feedback_data = {
        "question_id": str(uuid.uuid4()),
        "visit_id": str(test_visit.id),
        "response_type": "rating",
        "response_value": 5
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 404
    assert "Question not found" in response.json()["detail"]


def test_submit_feedback_wrong_patient(
    client: TestClient,
    patient_token_headers: dict[str, str],
    test_visit,
    db: Session
) -> None:
    """Test that patients cannot submit feedback for other patients' visits."""
    from app.tests.utils.user import create_random_user
    from sqlmodel import select
    from app.models import UserType
    
    # Create another patient's visit
    patient_type = db.exec(select(UserType).where(UserType.name == "patient")).first()
    other_patient = create_random_user(db)
    other_patient.user_type_id = patient_type.id
    other_patient.hospital_id = test_visit.patient.hospital_id
    db.add(other_patient)
    db.commit()
    
    from app.tests.utils.visit import create_test_visit
    other_visit = create_test_visit(db, other_patient.id, test_visit.doctor_id, test_visit.campaign_id)
    
    question = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING)
    
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": str(other_visit.id),  # Other patient's visit
        "response_type": "rating",
        "response_value": 5
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 403
    assert "Can only submit feedback for your own visits" in response.json()["detail"]


def test_submit_feedback_invalid_response_type(
    client: TestClient,
    patient_token_headers: dict[str, str],
    test_visit,
    db: Session
) -> None:
    """Test submitting feedback with invalid response type."""
    question = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING)
    
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": str(test_visit.id),
        "response_type": "invalid_type",
        "response_value": "test"
    }
    
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient_token_headers,
        json=feedback_data,
    )
    assert response.status_code == 400
    assert "Invalid response type" in response.json()["detail"]


def test_read_visit_responses(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test reading feedback responses for a visit."""
    # Create questions and responses
    q1 = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING, "Question 1")
    q2 = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.YES_NO, "Question 2")
    q3 = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.FREE_FORM, "Question 3")
    
    # Submit responses
    create_test_feedback_response(db, q1.id, patient_user.id, test_visit.id, "rating", 9)
    create_test_feedback_response(db, q2.id, patient_user.id, test_visit.id, "yes_no", True)
    create_test_feedback_response(db, q3.id, patient_user.id, test_visit.id, "free_form", "Great service!")
    
    response = client.get(
        f"{settings.API_V1_STR}/feedback/responses/visit/{test_visit.id}",
        headers=patient_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) == 3
    
    # Check response details
    for resp in content:
        assert "question" in resp
        assert "response_value" in resp
        assert "submission_time" in resp
        
        if resp["question"]["name"] == "Question 1":
            assert resp["response_value"] == 9
        elif resp["question"]["name"] == "Question 2":
            assert resp["response_value"] == True
        elif resp["question"]["name"] == "Question 3":
            assert resp["response_value"] == "Great service!"


def test_read_visit_responses_unauthorized(
    client: TestClient,
    patient_token_headers: dict[str, str],
    db: Session
) -> None:
    """Test that patients cannot read other patients' feedback."""
    from app.tests.utils.user import create_random_user
    from app.tests.utils.visit import create_test_visit
    from sqlmodel import select
    from app.models import UserType
    
    # Create another patient's visit
    patient_type = db.exec(select(UserType).where(UserType.name == "patient")).first()
    other_patient = create_random_user(db)
    other_patient.user_type_id = patient_type.id
    db.add(other_patient)
    db.commit()
    
    other_visit = create_test_visit(db, other_patient.id, db.exec(select(User).where(User.user_type_id == db.exec(select(UserType).where(UserType.name == "doctor")).first().id)).first().id)
    
    response = client.get(
        f"{settings.API_V1_STR}/feedback/responses/visit/{other_visit.id}",
        headers=patient_token_headers,
    )
    assert response.status_code == 403


def test_read_my_feedback(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test reading patient's own feedback history."""
    # Create multiple visits and responses
    from app.tests.utils.visit import create_test_visit
    from app.tests.utils.campaign import create_test_campaign
    
    # Create another campaign and visit
    campaign2 = create_test_campaign(db, test_visit.doctor.hospital_id, name="Second Campaign")
    visit2 = create_test_visit(db, patient_user.id, test_visit.doctor_id, campaign2.id)
    
    # Create questions and responses for both visits
    q1 = create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING, "Visit 1 Question")
    q2 = create_test_question(db, campaign2.id, QuestionTypeEnum.RATING, "Visit 2 Question")
    
    create_test_feedback_response(db, q1.id, patient_user.id, test_visit.id, "rating", 8)
    create_test_feedback_response(db, q2.id, patient_user.id, visit2.id, "rating", 9)
    
    response = client.get(
        f"{settings.API_V1_STR}/feedback/responses/my-feedback/",
        headers=patient_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) >= 2
    
    # Check response structure
    for resp in content:
        assert "question" in resp
        assert "response_value" in resp
        assert "submission_time" in resp
        assert "visit_id" in resp
        assert "campaign" in resp["question"]


def test_feedback_complete_workflow(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user,
    test_visit,
    db: Session
) -> None:
    """Test complete feedback workflow for a visit."""
    # Create multiple questions
    questions = [
        create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.RATING, "Overall satisfaction"),
        create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.YES_NO, "Would you recommend us?"),
        create_test_question(db, test_visit.campaign_id, QuestionTypeEnum.FREE_FORM, "Additional comments")
    ]
    
    # Check initial visit status
    response = client.get(
        f"{settings.API_V1_STR}/feedback/visits/",
        headers=patient_token_headers,
    )
    assert response.status_code == 200
    visits = response.json()
    visit_data = next(v for v in visits if v["id"] == str(test_visit.id))
    assert visit_data["has_feedback"] == False
    assert visit_data["answered_questions"] == 0
    assert visit_data["total_questions"] == 3
    
    # Submit responses for all questions
    responses = [
        {"question_id": str(questions[0].id), "visit_id": str(test_visit.id), "response_type": "rating", "response_value": 9},
        {"question_id": str(questions[1].id), "visit_id": str(test_visit.id), "response_type": "yes_no", "response_value": True},
        {"question_id": str(questions[2].id), "visit_id": str(test_visit.id), "response_type": "free_form", "response_value": "Excellent service!"}
    ]
    
    for feedback_data in responses:
        response = client.post(
            f"{settings.API_V1_STR}/feedback/responses/submit/",
            headers=patient_token_headers,
            json=feedback_data,
        )
        assert response.status_code == 200
    
    # Check final visit status
    response = client.get(
        f"{settings.API_V1_STR}/feedback/visits/",
        headers=patient_token_headers,
    )
    assert response.status_code == 200
    visits = response.json()
    visit_data = next(v for v in visits if v["id"] == str(test_visit.id))
    assert visit_data["has_feedback"] == True
    assert visit_data["answered_questions"] == 3
    assert visit_data["total_questions"] == 3


from app.models import User