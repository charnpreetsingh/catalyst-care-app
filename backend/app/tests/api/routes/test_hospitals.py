import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import Hospital
from app.tests.utils.hospital import create_random_hospital


def test_create_hospital(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test creating a new hospital as superuser."""
    data = {"name": "Test Hospital"}
    response = client.post(
        f"{settings.API_V1_STR}/hospitals/",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert "id" in content


def test_create_hospital_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    """Test that normal users cannot create hospitals."""
    data = {"name": "Test Hospital"}
    response = client.post(
        f"{settings.API_V1_STR}/hospitals/",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 403


def test_create_hospital_duplicate_name(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test creating a hospital with duplicate name."""
    # Note: The current implementation doesn't check for duplicate names
    # This test documents the current behavior
    hospital = create_random_hospital(db)
    data = {"name": hospital.name}
    response = client.post(
        f"{settings.API_V1_STR}/hospitals/",
        headers=superuser_token_headers,
        json=data,
    )
    # Currently allows duplicates - this might need to be fixed in the API
    assert response.status_code == 200


def test_read_hospitals(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test reading all hospitals."""
    # Create test hospitals
    hospital1 = create_random_hospital(db)
    hospital2 = create_random_hospital(db)
    
    response = client.get(
        f"{settings.API_V1_STR}/hospitals/",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert isinstance(content, list)
    # At least our 2 hospitals should be there
    assert len(content) >= 2
    hospital_names = [h["name"] for h in content]
    assert hospital1.name in hospital_names
    assert hospital2.name in hospital_names


def test_read_hospital_by_id(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test reading a specific hospital by ID."""
    hospital = create_random_hospital(db)
    
    response = client.get(
        f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["id"] == str(hospital.id)
    assert content["name"] == hospital.name


def test_read_hospital_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    """Test reading a non-existent hospital."""
    import uuid
    fake_id = uuid.uuid4()
    
    response = client.get(
        f"{settings.API_V1_STR}/hospitals/{fake_id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404


@pytest.mark.skip(reason="Update endpoint not implemented")
def test_update_hospital(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test updating a hospital."""
    hospital = create_random_hospital(db)
    data = {"name": "Updated Hospital Name"}
    
    response = client.put(
        f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        headers=superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["name"] == data["name"]
    assert content["id"] == str(hospital.id)


@pytest.mark.skip(reason="Update endpoint not implemented")
def test_update_hospital_normal_user(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    """Test that normal users cannot update hospitals."""
    hospital = create_random_hospital(db)
    data = {"name": "Updated Name"}
    
    response = client.put(
        f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        headers=normal_user_token_headers,
        json=data,
    )
    assert response.status_code == 403


@pytest.mark.skip(reason="Delete endpoint not implemented")
def test_delete_hospital(
    client: TestClient, superuser_token_headers: dict[str, str], db: Session
) -> None:
    """Test deleting a hospital."""
    hospital = create_random_hospital(db)
    
    response = client.delete(
        f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Hospital deleted successfully"
    
    # Verify it's deleted
    response = client.get(
        f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 404


@pytest.mark.skip(reason="Delete endpoint not implemented")
def test_delete_hospital_with_users(
    client: TestClient, 
    superuser_token_headers: dict[str, str], 
    db: Session,
    doctor_user
) -> None:
    """Test deleting a hospital that has associated users."""
    hospital_id = doctor_user.hospital_id
    
    response = client.delete(
        f"{settings.API_V1_STR}/hospitals/{hospital_id}",
        headers=superuser_token_headers,
    )
    assert response.status_code == 400
    assert "has associated users" in response.json()["detail"]


def test_hospitals_permissions(
    client: TestClient,
    doctor_token_headers: dict[str, str],
    patient_token_headers: dict[str, str],
    db: Session
) -> None:
    """Test that doctors and patients can read hospitals but not modify."""
    hospital = create_random_hospital(db)
    
    # Test reading hospitals
    for headers in [doctor_token_headers, patient_token_headers]:
        response = client.get(
            f"{settings.API_V1_STR}/hospitals/",
            headers=headers,
        )
        assert response.status_code == 200
        
        response = client.get(
            f"{settings.API_V1_STR}/hospitals/{hospital.id}",
            headers=headers,
        )
        assert response.status_code == 200
    
    # Test modifying hospitals (should fail)
    for headers in [doctor_token_headers, patient_token_headers]:
        # Create
        response = client.post(
            f"{settings.API_V1_STR}/hospitals/",
            headers=headers,
            json={"name": "New Hospital"},
        )
        assert response.status_code == 403
        
        # Update - endpoint not implemented
        # response = client.put(
        #     f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        #     headers=headers,
        #     json={"name": "Updated"},
        # )
        # assert response.status_code == 403
        
        # Delete - endpoint not implemented  
        # response = client.delete(
        #     f"{settings.API_V1_STR}/hospitals/{hospital.id}",
        #     headers=headers,
        # )
        # assert response.status_code == 403