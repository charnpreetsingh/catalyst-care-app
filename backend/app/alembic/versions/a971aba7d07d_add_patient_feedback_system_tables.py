"""Add patient feedback system tables

Revision ID: a971aba7d07d
Revises: 1a31ce608336
Create Date: 2025-08-04 05:39:30.000000

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision = 'a971aba7d07d'
down_revision = '1a31ce608336'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create UserType table
    op.create_table('usertype',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create Hospital table
    op.create_table('hospital',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create StrategyType table
    op.create_table('strategytype',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.Enum('RANDOM', 'AI', 'TOP10', name='strategytypeenum'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create Strategy table
    op.create_table('strategy',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('strategy_type_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['strategy_type_id'], ['strategytype.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create QuestionType table
    op.create_table('questiontype',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.Enum('RATING', 'YES_NO', 'TEMPLATED', 'FREE_FORM', name='questiontypeenum'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create ResponseType table
    op.create_table('responsetype',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Add new columns to User table
    op.add_column('user', sa.Column('user_type_id', sa.UUID(), nullable=True))
    op.add_column('user', sa.Column('hospital_id', sa.UUID(), nullable=True))
    op.create_foreign_key(None, 'user', 'usertype', ['user_type_id'], ['id'])
    op.create_foreign_key(None, 'user', 'hospital', ['hospital_id'], ['id'])
    
    # Create SurveyCampaign table
    op.create_table('surveycampaign',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('strategy_id', sa.UUID(), nullable=False),
    sa.Column('hospital_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['hospital_id'], ['hospital.id'], ),
    sa.ForeignKeyConstraint(['strategy_id'], ['strategy.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create Question table
    op.create_table('question',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('detail', sa.String(length=1000), nullable=True),
    sa.Column('survey_campaign_id', sa.UUID(), nullable=False),
    sa.Column('question_type_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['question_type_id'], ['questiontype.id'], ),
    sa.ForeignKeyConstraint(['survey_campaign_id'], ['surveycampaign.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create PatientVisit table
    op.create_table('patientvisit',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('visited_at', sa.DateTime(), nullable=False),
    sa.Column('patient_id', sa.UUID(), nullable=False),
    sa.Column('doctor_id', sa.UUID(), nullable=False),
    sa.Column('campaign_id', sa.UUID(), nullable=True),
    sa.ForeignKeyConstraint(['doctor_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['patient_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['campaign_id'], ['surveycampaign.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create VisitOutcomes table
    op.create_table('visitoutcomes',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('detail', sa.String(length=1000), nullable=True),
    sa.Column('diagnosis', sa.String(length=500), nullable=True),
    sa.Column('doctor_id', sa.UUID(), nullable=False),
    sa.Column('patient_visit_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['doctor_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['patient_visit_id'], ['patientvisit.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create YesNoResponse table
    op.create_table('yesnoresponse',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('entry_text', sa.Boolean(), nullable=False),
    sa.Column('response_type_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['response_type_id'], ['responsetype.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create RatingResponse table
    op.create_table('ratingresponse',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('entry_number', sa.Integer(), nullable=False),
    sa.Column('response_type_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['response_type_id'], ['responsetype.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create FreeFormResponse table
    op.create_table('freeformresponse',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('entry_text', sa.String(length=5000), nullable=False),
    sa.Column('response_type_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['response_type_id'], ['responsetype.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    
    # Create QuestionResponse table
    op.create_table('questionresponse',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('submission_time', sa.DateTime(), nullable=False),
    sa.Column('question_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('concrete_response_type_id', sa.UUID(), nullable=False),
    sa.Column('actual_response_id', sa.UUID(), nullable=False),
    sa.Column('patient_visit_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['concrete_response_type_id'], ['responsetype.id'], ),
    sa.ForeignKeyConstraint(['patient_visit_id'], ['patientvisit.id'], ),
    sa.ForeignKeyConstraint(['question_id'], ['question.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('questionresponse')
    op.drop_table('freeformresponse')
    op.drop_table('ratingresponse')
    op.drop_table('yesnoresponse')
    op.drop_table('visitoutcomes')
    op.drop_table('patientvisit')
    op.drop_table('question')
    op.drop_table('surveycampaign')
    
    # Remove foreign keys and columns from User table
    op.drop_constraint(None, 'user', type_='foreignkey')
    op.drop_constraint(None, 'user', type_='foreignkey')
    op.drop_column('user', 'hospital_id')
    op.drop_column('user', 'user_type_id')
    
    # Drop remaining tables
    op.drop_table('responsetype')
    op.drop_table('questiontype')
    op.drop_table('strategy')
    op.drop_table('strategytype')
    op.drop_table('hospital')
    op.drop_table('usertype')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS strategytypeenum')
    op.execute('DROP TYPE IF EXISTS questiontypeenum')