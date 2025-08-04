import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import settings
from app.models import User, UserType, Hospital, SurveyCampaign, QuestionTypeEnum, StrategyType, Strategy, QuestionType
from app.tests.utils.user import create_random_user
from app.tests.utils.hospital import create_random_hospital
from app.tests.utils.campaign import create_test_strategy


def test_complete_healthcare_workflow(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    db: Session
) -> None:
    """Test complete healthcare workflow from hospital setup to feedback collection."""
    
    # Step 1: Create a hospital
    hospital_data = {"name": "Integration Test Hospital"}
    response = client.post(
        f"{settings.API_V1_STR}/hospitals/",
        headers=superuser_token_headers,
        json=hospital_data,
    )
    assert response.status_code == 200
    hospital = response.json()
    hospital_id = hospital["id"]
    
    # Step 2: Create user types if they don't exist
    doctor_type = db.exec(select(UserType).where(UserType.name == "doctor")).first()
    if not doctor_type:
        doctor_type = UserType(name="doctor")
        db.add(doctor_type)
    
    patient_type = db.exec(select(UserType).where(UserType.name == "patient")).first()
    if not patient_type:
        patient_type = UserType(name="patient")
        db.add(patient_type)
    
    db.commit()
    
    # Create strategy types if they don't exist
    strategy_type = db.exec(select(StrategyType).where(StrategyType.name == "random")).first()
    if not strategy_type:
        strategy_type = StrategyType(name="random")
        db.add(strategy_type)
        db.commit()
    
    # Create question types if they don't exist
    for qt_name in ["rating", "yes_no", "free_form", "templated"]:
        qt = db.exec(select(QuestionType).where(QuestionType.name == qt_name)).first()
        if not qt:
            qt = QuestionType(name=qt_name)
            db.add(qt)
    db.commit()
    
    # Step 3: Create doctor and patient users
    doctor_data = {
        "email": f"doctor_{datetime.now().timestamp()}@example.com",
        "password": "testpassword123",
        "full_name": "Dr. Test Doctor",
        "user_type_id": str(doctor_type.id),
        "hospital_id": hospital_id
    }
    response = client.post(
        f"{settings.API_V1_STR}/users/",
        headers=superuser_token_headers,
        json=doctor_data,
    )
    assert response.status_code == 200
    doctor = response.json()
    
    patient_data = {
        "email": f"patient_{datetime.now().timestamp()}@example.com",
        "password": "testpassword123",
        "full_name": "Test Patient",
        "user_type_id": str(patient_type.id),
        "hospital_id": hospital_id
    }
    response = client.post(
        f"{settings.API_V1_STR}/users/",
        headers=superuser_token_headers,
        json=patient_data,
    )
    assert response.status_code == 200
    patient = response.json()
    
    # Step 4: Authenticate as doctor
    doctor_login = {
        "username": doctor_data["email"],
        "password": doctor_data["password"]
    }
    response = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=doctor_login,
    )
    assert response.status_code == 200
    doctor_token = response.json()["access_token"]
    doctor_headers = {"Authorization": f"Bearer {doctor_token}"}
    
    # Step 5: Switch to superuser to create a campaign (only admins can create campaigns)
    superuser_login = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD
    }
    response = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=superuser_login,
    )
    assert response.status_code == 200
    superuser_token = response.json()["access_token"]
    superuser_headers = {"Authorization": f"Bearer {superuser_token}"}
    
    campaign_data = {
        "name": "Patient Satisfaction Survey",
        "hospital_id": hospital_id,
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=superuser_headers,
        json=campaign_data,
    )
    if response.status_code != 200:
        print(f"Campaign creation failed: {response.json()}")
    assert response.status_code == 200
    campaign = response.json()
    campaign_id = campaign["id"]
    
    # Step 6: Add questions to the campaign (using superuser)
    # Get question types
    response = client.get(
        f"{settings.API_V1_STR}/surveys/question-types/",
        headers=superuser_headers,
    )
    assert response.status_code == 200
    question_types = {qt["name"]: qt["id"] for qt in response.json()}
    
    questions = [
        {
            "name": "How would you rate your overall experience?",
            "detail": "Please rate from 1 to 10",
            "survey_campaign_id": campaign_id,
            "question_type_id": question_types.get("rating")
        },
        {
            "name": "Would you recommend our hospital to others?",
            "detail": "Please answer yes or no",
            "survey_campaign_id": campaign_id,
            "question_type_id": question_types.get("yes_no")
        },
        {
            "name": "Any additional comments?",
            "detail": "Please share your thoughts",
            "survey_campaign_id": campaign_id,
            "question_type_id": question_types.get("free_form")
        }
    ]
    
    created_questions = []
    for question_data in questions:
        response = client.post(
            f"{settings.API_V1_STR}/surveys/campaigns/{campaign_id}/questions/",
            headers=superuser_headers,
            json=question_data,
        )
        if response.status_code != 200:
            print(f"Question creation failed: {response.json()}")
            print(f"Question data: {question_data}")
            print(f"Available question types: {question_types}")
        assert response.status_code == 200
        created_questions.append(response.json())
    
    # Step 7: Doctor creates a patient visit with the campaign
    visit_data = {
        "visit_in": {
            "patient_id": patient["id"],
            "campaign_id": campaign_id,
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": doctor["id"]
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_headers,
        json=visit_data,
    )
    assert response.status_code == 200
    visit = response.json()
    visit_id = visit["id"]
    
    # Add outcome to the visit
    outcome_data = {
        "diagnosis": "Regular checkup - all good",
        "detail": "Patient is in good health",
        "doctor_id": doctor["id"],
        "patient_visit_id": visit_id
    }
    response = client.put(
        f"{settings.API_V1_STR}/visits/{visit_id}/outcome",
        headers=doctor_headers,
        json=outcome_data,
    )
    assert response.status_code == 200
    
    # Step 8: Authenticate as patient
    patient_login = {
        "username": patient_data["email"],
        "password": patient_data["password"]
    }
    response = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=patient_login,
    )
    assert response.status_code == 200
    patient_token = response.json()["access_token"]
    patient_headers = {"Authorization": f"Bearer {patient_token}"}
    
    # Step 9: Patient views their visits
    response = client.get(
        f"{settings.API_V1_STR}/feedback/visits/",
        headers=patient_headers,
    )
    assert response.status_code == 200
    visits = response.json()
    assert len(visits) >= 1
    patient_visit = next(v for v in visits if v["id"] == visit_id)
    assert patient_visit["has_feedback"] == False
    assert patient_visit["total_questions"] == 3
    assert patient_visit["answered_questions"] == 0
    
    # Step 10: Patient submits feedback for each question
    feedback_responses = [
        {
            "question_id": created_questions[0]["id"],  # Rating question
            "visit_id": visit_id,
            "response_type": "rating",
            "response_value": 9
        },
        {
            "question_id": created_questions[1]["id"],  # Yes/No question
            "visit_id": visit_id,
            "response_type": "yes_no",
            "response_value": True
        },
        {
            "question_id": created_questions[2]["id"],  # Free form question
            "visit_id": visit_id,
            "response_type": "free_form",
            "response_value": "The staff was very professional and caring!"
        }
    ]
    
    for feedback in feedback_responses:
        response = client.post(
            f"{settings.API_V1_STR}/feedback/responses/submit/",
            headers=patient_headers,
            json=feedback,
        )
        assert response.status_code == 200
    
    # Step 11: Verify feedback is complete
    response = client.get(
        f"{settings.API_V1_STR}/feedback/visits/",
        headers=patient_headers,
    )
    assert response.status_code == 200
    visits = response.json()
    patient_visit = next(v for v in visits if v["id"] == visit_id)
    assert patient_visit["has_feedback"] == True
    assert patient_visit["answered_questions"] == 3
    
    # Step 12: Doctor views the feedback
    response = client.get(
        f"{settings.API_V1_STR}/feedback/responses/visit/{visit_id}",
        headers=doctor_headers,
    )
    assert response.status_code == 200
    feedback_data = response.json()
    assert len(feedback_data) == 3
    
    # Verify feedback values
    for fb in feedback_data:
        if fb["question"]["name"] == "How would you rate your overall experience?":
            assert fb["response_value"] == 9
        elif fb["question"]["name"] == "Would you recommend our hospital to others?":
            assert fb["response_value"] == True
        elif fb["question"]["name"] == "Any additional comments?":
            assert fb["response_value"] == "The staff was very professional and caring!"


def test_multi_campaign_workflow(
    client: TestClient,
    test_hospital,
    doctor_user,
    patient_user,
    db: Session
) -> None:
    """Test workflow with multiple campaigns and selective feedback."""
    from app.tests.utils.user import authentication_token_from_email
    
    # Create strategy types if they don't exist
    strategy_type = db.exec(select(StrategyType).where(StrategyType.name == "random")).first()
    if not strategy_type:
        strategy_type = StrategyType(name="random")
        db.add(strategy_type)
        db.commit()
    
    # Get auth headers
    doctor_headers = authentication_token_from_email(
        client=client, email=doctor_user.email, db=db
    )
    patient_headers = authentication_token_from_email(
        client=client, email=patient_user.email, db=db
    )
    
    # Get superuser headers for creating campaigns
    superuser_login = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD
    }
    response = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=superuser_login,
    )
    assert response.status_code == 200
    superuser_token = response.json()["access_token"]
    superuser_headers = {"Authorization": f"Bearer {superuser_token}"}
    
    # Create multiple campaigns
    campaigns = []
    for i in range(3):
        campaign_data = {
            "name": f"Campaign {i+1}",
            "hospital_id": str(test_hospital.id),
            "is_active": i < 2  # Only first 2 are active
        }
        response = client.post(
            f"{settings.API_V1_STR}/surveys/campaigns/",
            headers=superuser_headers,
            json=campaign_data,
        )
        assert response.status_code == 200
        campaigns.append(response.json())
    
    # Create visits with different campaigns
    visits = []
    for i, campaign in enumerate(campaigns[:2]):  # Only active campaigns
        visit_data = {
            "visit_in": {
                "patient_id": str(patient_user.id),
                "campaign_id": campaign["id"],
                "visited_at": (datetime.utcnow() - timedelta(days=i)).isoformat(),
                "doctor_id": str(doctor_user.id)
            }
        }
        response = client.post(
            f"{settings.API_V1_STR}/visits/",
            headers=doctor_headers,
            json=visit_data,
        )
        assert response.status_code == 200
        visits.append(response.json())
    
    # Create visit without campaign
    visit_data = {
        "visit_in": {
            "patient_id": str(patient_user.id),
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor_user.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_headers,
        json=visit_data,
    )
    assert response.status_code == 200
    visit_no_campaign = response.json()
    
    # Patient views visits
    response = client.get(
        f"{settings.API_V1_STR}/feedback/visits/",
        headers=patient_headers,
    )
    assert response.status_code == 200
    patient_visits = response.json()
    
    # Verify visit without campaign is marked as complete
    visit_no_campaign_data = next(v for v in patient_visits if v["id"] == visit_no_campaign["id"])
    assert visit_no_campaign_data["has_feedback"] == True  # No campaign = no feedback needed
    
    # Verify visits with campaigns are incomplete
    for visit in visits:
        visit_data = next(v for v in patient_visits if v["id"] == visit["id"])
        assert visit_data["has_feedback"] == False
        assert visit_data["campaign"] is not None


def test_role_based_access_workflow(
    client: TestClient,
    test_hospital,
    db: Session
) -> None:
    """Test role-based access control throughout the workflow."""
    from app.tests.utils.user import authentication_token_from_email
    
    # Create strategy types if they don't exist
    strategy_type = db.exec(select(StrategyType).where(StrategyType.name == "random")).first()
    if not strategy_type:
        strategy_type = StrategyType(name="random")
        db.add(strategy_type)
        db.commit()
    
    # Create question types if they don't exist
    for qt_name in ["rating", "yes_no", "free_form", "templated"]:
        qt = db.exec(select(QuestionType).where(QuestionType.name == qt_name)).first()
        if not qt:
            qt = QuestionType(name=qt_name)
            db.add(qt)
    db.commit()
    
    # Create users with different roles
    user_type_patient = db.exec(select(UserType).where(UserType.name == "patient")).first()
    user_type_doctor = db.exec(select(UserType).where(UserType.name == "doctor")).first()
    
    # Create two doctors and two patients
    doctor1 = create_random_user(db)
    doctor1.user_type_id = user_type_doctor.id
    doctor1.hospital_id = test_hospital.id
    
    doctor2 = create_random_user(db)
    doctor2.user_type_id = user_type_doctor.id
    doctor2.hospital_id = test_hospital.id
    
    patient1 = create_random_user(db)
    patient1.user_type_id = user_type_patient.id
    patient1.hospital_id = test_hospital.id
    
    patient2 = create_random_user(db)
    patient2.user_type_id = user_type_patient.id
    patient2.hospital_id = test_hospital.id
    
    db.add_all([doctor1, doctor2, patient1, patient2])
    db.commit()
    
    # Get auth headers
    doctor1_headers = authentication_token_from_email(client=client, email=doctor1.email, db=db)
    doctor2_headers = authentication_token_from_email(client=client, email=doctor2.email, db=db)
    patient1_headers = authentication_token_from_email(client=client, email=patient1.email, db=db)
    patient2_headers = authentication_token_from_email(client=client, email=patient2.email, db=db)
    
    # Get superuser headers for creating campaigns
    superuser_login = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD
    }
    response = client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=superuser_login,
    )
    assert response.status_code == 200
    superuser_token = response.json()["access_token"]
    superuser_headers = {"Authorization": f"Bearer {superuser_token}"}
    
    # Superuser creates a campaign
    campaign_data = {
        "name": "Test Campaign",
        "hospital_id": str(test_hospital.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=superuser_headers,
        json=campaign_data,
    )
    assert response.status_code == 200
    campaign = response.json()
    
    # Doctor1 creates visit for patient1
    visit_data = {
        "visit_in": {
            "patient_id": str(patient1.id),
            "campaign_id": campaign["id"],
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor1.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor1_headers,
        json=visit_data,
    )
    assert response.status_code == 200
    visit = response.json()
    
    # Doctor2 cannot view doctor1's visit details
    response = client.get(
        f"{settings.API_V1_STR}/visits/{visit['id']}",
        headers=doctor2_headers,
    )
    assert response.status_code == 403
    
    # Patient2 cannot submit feedback for patient1's visit
    from app.tests.utils.campaign import create_test_question
    question = create_test_question(db, campaign["id"], QuestionTypeEnum.RATING)
    
    feedback_data = {
        "question_id": str(question.id),
        "visit_id": visit["id"],
        "response_type": "rating",
        "response_value": 5
    }
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient2_headers,
        json=feedback_data,
    )
    assert response.status_code == 403
    
    # Patient1 can submit feedback for their own visit
    response = client.post(
        f"{settings.API_V1_STR}/feedback/responses/submit/",
        headers=patient1_headers,
        json=feedback_data,
    )
    assert response.status_code == 200
    
    # Both doctors can read the campaign (same hospital)
    response = client.get(
        f"{settings.API_V1_STR}/surveys/campaigns/{campaign['id']}",
        headers=doctor2_headers,
    )
    assert response.status_code == 200
    
    # Test that doctors cannot create campaigns
    doctor_campaign_data = {
        "name": "Doctor's Campaign",
        "hospital_id": str(test_hospital.id),
        "is_active": True
    }
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=doctor1_headers,
        json=doctor_campaign_data,
    )
    assert response.status_code == 403
    assert "Only administrators can create campaigns" in response.json()["detail"]
    
    # Test that patients cannot create campaigns
    response = client.post(
        f"{settings.API_V1_STR}/surveys/campaigns/",
        headers=patient1_headers,
        json=doctor_campaign_data,
    )
    assert response.status_code == 403
    assert "Only administrators can create campaigns" in response.json()["detail"]