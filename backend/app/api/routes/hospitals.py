from typing import Any
import uuid

from fastapi import APIRouter, HTTPException

from app import crud
from app.api.deps import CurrentUser, SessionDep
from app.models import Hospital, HospitalCreate, HospitalPublic, Message

router = APIRouter(tags=["hospitals"])


@router.post("/", response_model=HospitalPublic)
def create_hospital(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    hospital_in: HospitalCreate,
) -> Any:
    """
    Create new hospital.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )
    hospital = crud.create_hospital(session=session, hospital_in=hospital_in)
    return hospital


@router.get("/", response_model=list[HospitalPublic])
def read_hospitals(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve hospitals.
    """
    hospitals = crud.get_hospitals(session=session, skip=skip, limit=limit)
    return hospitals


@router.get("/{hospital_id}", response_model=HospitalPublic)
def read_hospital(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    hospital_id: uuid.UUID,
) -> Any:
    """
    Get hospital by ID.
    """
    hospital = crud.get_hospital(session=session, hospital_id=hospital_id)
    if not hospital:
        raise HTTPException(status_code=404, detail="Hospital not found")
    return hospital