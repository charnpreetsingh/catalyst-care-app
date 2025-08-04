import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import PatientVisit
from app.tests.utils.visit import create_test_visit, create_test_outcome
from app.tests.utils.user import create_random_user


def test_create_patient_visit(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    patient_user,
    test_campaign
) -> None:
    """Test creating a patient visit as a doctor."""
    data = {
        "visit_in": {
            "patient_id": str(patient_user.id),
            "campaign_id": str(test_campaign.id),
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor_user.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["patient_id"] == str(patient_user.id)
    assert content["campaign_id"] == str(test_campaign.id)
    assert "id" in content


def test_create_visit_with_outcome(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    patient_user
) -> None:
    """Test creating a visit with initial outcome."""
    # First create visit without outcome
    data = {
        "visit_in": {
            "patient_id": str(patient_user.id),
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor_user.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert "id" in content
    visit_id = content["id"]
    
    # Now add outcome to the visit
    outcome_data = {
        "diagnosis": "Initial diagnosis",
        "detail": "Initial assessment details",
        "doctor_id": str(doctor_user.id),
        "patient_visit_id": visit_id
    }
    response = client.put(
        f"{settings.API_V1_STR}/visits/{visit_id}/outcome",
        headers=doctor_token_headers,
        json=outcome_data,
    )
    if response.status_code != 200:
        print(f"Outcome response status: {response.status_code}")
        print(f"Outcome response body: {response.json()}")
    assert response.status_code == 200
    outcome = response.json()
    assert outcome["diagnosis"] == "Initial diagnosis"
    assert outcome["detail"] == "Initial assessment details"
    
    # Verify outcome was created by fetching visit details
    response = client.get(
        f"{settings.API_V1_STR}/visits/{visit_id}",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    visit_details = response.json()
    assert visit_details["outcome"] is not None
    assert visit_details["outcome"]["diagnosis"] == "Initial diagnosis"


def test_create_visit_invalid_patient(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user
) -> None:
    """Test creating a visit for a non-patient user."""
    data = {
        "visit_in": {
            "patient_id": str(doctor_user.id),  # Doctor, not patient
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor_user.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 400
    assert "not a patient" in response.json()["detail"]


def test_create_visit_invalid_campaign(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    patient_user,
    db: Session
) -> None:
    """Test creating a visit with invalid campaign."""
    import uuid
    
    data = {
        "visit_in": {
            "patient_id": str(patient_user.id),
            "campaign_id": str(uuid.uuid4()),  # Non-existent campaign
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor_user.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 404
    assert "Campaign not found" in response.json()["detail"]


def test_create_visit_wrong_hospital_campaign(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    patient_user,
    db: Session
) -> None:
    """Test creating a visit with campaign from different hospital."""
    from app.tests.utils.hospital import create_random_hospital
    from app.tests.utils.campaign import create_test_campaign
    
    other_hospital = create_random_hospital(db)
    other_campaign = create_test_campaign(db, other_hospital.id)
    
    data = {
        "visit_in": {
            "patient_id": str(patient_user.id),
            "campaign_id": str(other_campaign.id),
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(doctor_user.id)
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=doctor_token_headers,
        json=data,
    )
    assert response.status_code == 403
    assert "Campaign does not belong to your hospital" in response.json()["detail"]


def test_create_visit_as_patient(
    client: TestClient,
    patient_token_headers: dict[str, str],
    patient_user
) -> None:
    """Test that patients cannot create visits."""
    data = {
        "visit_in": {
            "patient_id": str(patient_user.id),
            "visited_at": datetime.utcnow().isoformat(),
            "doctor_id": str(patient_user.id)  # Using patient's ID as doctor
        }
    }
    response = client.post(
        f"{settings.API_V1_STR}/visits/",
        headers=patient_token_headers,
        json=data,
    )
    assert response.status_code == 403
    assert "Only doctors can create patient visits" in response.json()["detail"]


def test_get_my_visits_doctor(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    patient_user,
    test_campaign,
    db: Session
) -> None:
    """Test doctor getting their patient visits."""
    # Create test visits
    visit1 = create_test_visit(db, patient_user.id, doctor_user.id, test_campaign.id)
    visit2 = create_test_visit(db, patient_user.id, doctor_user.id)
    
    # Create outcome for visit1
    outcome = create_test_outcome(db, visit1.id, doctor_user.id, "Test diagnosis")
    
    response = client.get(
        f"{settings.API_V1_STR}/visits/my-visits",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) >= 2
    
    # Check visit details
    visit1_data = next(v for v in content if v["id"] == str(visit1.id))
    assert visit1_data["patient"]["id"] == str(patient_user.id)
    assert visit1_data["outcome"] is not None
    assert visit1_data["outcome"]["diagnosis"] == "Test diagnosis"
    assert visit1_data["campaign"]["id"] == str(test_campaign.id)
    
    visit2_data = next(v for v in content if v["id"] == str(visit2.id))
    assert visit2_data["outcome"] is None
    assert "campaign" not in visit2_data or visit2_data.get("campaign") is None


def test_get_my_visits_patient(
    client: TestClient,
    patient_token_headers: dict[str, str]
) -> None:
    """Test that patients cannot access my-visits endpoint."""
    response = client.get(
        f"{settings.API_V1_STR}/visits/my-visits",
        headers=patient_token_headers,
    )
    assert response.status_code == 403
    assert "Only doctors can view patient visits" in response.json()["detail"]


def test_get_visit_details(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    test_visit
) -> None:
    """Test getting specific visit details."""
    response = client.get(
        f"{settings.API_V1_STR}/visits/{test_visit.id}",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["id"] == str(test_visit.id)
    assert "patient" in content
    assert "campaign" in content


def test_get_visit_details_unauthorized(
    client: TestClient,
    test_visit,
    db: Session
) -> None:
    """Test that doctors cannot view other doctors' visits."""
    # Create another doctor
    from app.tests.utils.user import create_random_user
    from sqlmodel import select
    from app.models import UserType
    
    doctor_type = db.exec(select(UserType).where(UserType.name == "doctor")).first()
    other_doctor = create_random_user(db)
    other_doctor.user_type_id = doctor_type.id
    other_doctor.hospital_id = test_visit.doctor.hospital_id
    db.add(other_doctor)
    db.commit()
    
    # Get token for other doctor
    other_doctor_headers = authentication_token_from_email(
        client=client, email=other_doctor.email, db=db
    )
    
    response = client.get(
        f"{settings.API_V1_STR}/visits/{test_visit.id}",
        headers=other_doctor_headers,
    )
    assert response.status_code == 403
    assert "You can only view your own patient visits" in response.json()["detail"]


def test_update_visit_outcome(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    test_visit,
    db: Session
) -> None:
    """Test updating visit outcome."""
    # First add an outcome
    outcome_data = {
        "diagnosis": "Updated diagnosis",
        "detail": "Detailed outcome notes",
        "doctor_id": str(doctor_user.id),
        "patient_visit_id": str(test_visit.id)
    }
    
    response = client.put(
        f"{settings.API_V1_STR}/visits/{test_visit.id}/outcome",
        headers=doctor_token_headers,
        json=outcome_data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["diagnosis"] == outcome_data["diagnosis"]
    assert content["detail"] == outcome_data["detail"]


def test_update_existing_outcome(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    doctor_user,
    test_visit,
    db: Session
) -> None:
    """Test updating an existing outcome."""
    # Create initial outcome
    create_test_outcome(db, test_visit.id, doctor_user.id, "Initial diagnosis")
    
    # Update it
    outcome_data = {
        "diagnosis": "Final diagnosis",
        "detail": "Updated after tests",
        "doctor_id": str(doctor_user.id),
        "patient_visit_id": str(test_visit.id)
    }
    
    response = client.put(
        f"{settings.API_V1_STR}/visits/{test_visit.id}/outcome",
        headers=doctor_token_headers,
        json=outcome_data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["diagnosis"] == outcome_data["diagnosis"]
    assert content["detail"] == outcome_data["detail"]


def test_update_visit_campaign(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    test_visit,
    test_hospital,
    db: Session
) -> None:
    """Test updating visit campaign assignment."""
    from app.tests.utils.campaign import create_test_campaign
    
    # Create a new campaign
    new_campaign = create_test_campaign(db, test_hospital.id, name="New Campaign")
    
    response = client.patch(
        f"{settings.API_V1_STR}/visits/{test_visit.id}/campaign",
        headers=doctor_token_headers,
        params={"campaign_id": str(new_campaign.id)},
    )
    assert response.status_code == 200
    content = response.json()
    assert "Campaign assignment updated successfully" in content["message"]
    
    # Verify the update
    response = client.get(
        f"{settings.API_V1_STR}/visits/{test_visit.id}",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    visit_data = response.json()
    assert visit_data["campaign"]["id"] == str(new_campaign.id)


def test_remove_visit_campaign(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    test_visit
) -> None:
    """Test removing campaign assignment from visit."""
    # To remove campaign, don't pass campaign_id parameter
    response = client.patch(
        f"{settings.API_V1_STR}/visits/{test_visit.id}/campaign",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    
    # Verify removal
    response = client.get(
        f"{settings.API_V1_STR}/visits/{test_visit.id}",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    visit_data = response.json()
    assert visit_data["campaign_id"] is None


def test_get_patients_list(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    test_hospital,
    db: Session
) -> None:
    """Test getting list of patients for creating visits."""
    # Create test patients
    from sqlmodel import select
    from app.models import UserType
    
    patient_type = db.exec(select(UserType).where(UserType.name == "patient")).first()
    
    patients = []
    for i in range(3):
        patient = create_random_user(db)
        patient.user_type_id = patient_type.id
        patient.hospital_id = test_hospital.id
        patient.full_name = f"Test Patient {i}"
        db.add(patient)
        patients.append(patient)
    db.commit()
    
    response = client.get(
        f"{settings.API_V1_STR}/visits/patients/list",
        headers=doctor_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content) >= 3
    
    # Check patient details
    patient_names = [p["full_name"] for p in content]
    for patient in patients:
        assert patient.full_name in patient_names


def test_get_patients_list_unauthorized(
    client: TestClient,
    patient_token_headers: dict[str, str]
) -> None:
    """Test that patients cannot access patients list."""
    response = client.get(
        f"{settings.API_V1_STR}/visits/patients/list",
        headers=patient_token_headers,
    )
    assert response.status_code == 403
    assert "Only doctors can view patients list" in response.json()["detail"]


from app.tests.utils.user import authentication_token_from_email