#!/usr/bin/env python3
"""Script to add doctor and patient user types to the database."""

from sqlmodel import Session, select
from app.core.db import engine
from app.models import UserType
from app.core.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def add_user_types():
    """Add doctor and patient user types to the database."""
    user_types_data = [
        {"name": "doctor"},
        {"name": "patient"}
    ]
    
    with Session(engine) as session:
        # Check if user types already exist
        for user_type_data in user_types_data:
            existing = session.exec(
                select(UserType).where(UserType.name == user_type_data["name"])
            ).first()
            
            if existing:
                logger.info(f"User type '{user_type_data['name']}' already exists")
            else:
                user_type = UserType(**user_type_data)
                session.add(user_type)
                logger.info(f"Created user type: {user_type_data['name']}")
        
        session.commit()
        logger.info("User types added successfully!")
        
        # List all user types
        all_user_types = session.exec(select(UserType)).all()
        logger.info("\nAll user types in database:")
        for ut in all_user_types:
            logger.info(f"  - ID: {ut.id}, Name: {ut.name}")


if __name__ == "__main__":
    add_user_types()