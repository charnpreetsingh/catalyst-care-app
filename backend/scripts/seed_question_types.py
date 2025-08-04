#!/usr/bin/env python3
"""Script to seed question types and a default strategy to the database."""

from sqlmodel import Session, select
from app.core.db import engine
from app.models import QuestionType, QuestionTypeEnum, Strategy, StrategyType, StrategyTypeEnum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed_question_types():
    """Add all question types to the database."""
    question_types = [
        QuestionTypeEnum.RATING,
        QuestionTypeEnum.YES_NO,
        QuestionTypeEnum.TEMPLATED,
        QuestionTypeEnum.FREE_FORM,
    ]
    
    with Session(engine) as session:
        # Check and add question types
        for qt_name in question_types:
            existing = session.exec(
                select(QuestionType).where(QuestionType.name == qt_name)
            ).first()
            
            if existing:
                logger.info(f"Question type '{qt_name.value}' already exists")
            else:
                question_type = QuestionType(name=qt_name)
                session.add(question_type)
                logger.info(f"Created question type: {qt_name.value}")
        
        # Check if we need a default strategy type
        strategy_types = session.exec(select(StrategyType)).all()
        if not strategy_types:
            # Create a RANDOM strategy type
            random_strategy_type = StrategyType(name=StrategyTypeEnum.RANDOM)
            session.add(random_strategy_type)
            session.commit()
            logger.info("Created RANDOM strategy type")
            
            # Create a default strategy
            default_strategy = Strategy(
                name="Default Random Strategy",
                strategy_type_id=random_strategy_type.id
            )
            session.add(default_strategy)
            logger.info("Created default strategy")
        
        session.commit()
        logger.info("Question types seeded successfully!")
        
        # List all question types
        all_question_types = session.exec(select(QuestionType)).all()
        logger.info("\nAll question types in database:")
        for qt in all_question_types:
            logger.info(f"  - ID: {qt.id}, Name: {qt.name.value}")


if __name__ == "__main__":
    seed_question_types()