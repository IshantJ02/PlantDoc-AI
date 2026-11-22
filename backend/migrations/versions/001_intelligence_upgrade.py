"""PlantDoc AI — Migration 001: Intelligence Upgrade

Revision ID: 001_intelligence_upgrade
Revises: 
Create Date: 2026-08-31

Adds columns for PlantVisionGate, general plant ID, disease capability,
diagnostic uncertainty engine, and execution trace telemetry.
"""

from alembic import op
import sqlalchemy as sa


revision = '001_intelligence_upgrade'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add new columns to diagnoses table with nullable=True
    op.add_column('diagnoses', sa.Column('image_quality_details', sa.Text(), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_detected', sa.Boolean(), nullable=True, server_default=sa.true()))
    op.add_column('diagnoses', sa.Column('plant_detection_confidence', sa.Float(), nullable=True))
    op.add_column('diagnoses', sa.Column('subject_type', sa.String(length=30), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_common_name', sa.String(length=200), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_scientific_name', sa.String(length=300), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_family', sa.String(length=200), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_type', sa.String(length=50), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_id_confidence', sa.Float(), nullable=True))
    op.add_column('diagnoses', sa.Column('plant_id_method', sa.String(length=50), nullable=True))
    op.add_column('diagnoses', sa.Column('disease_supported', sa.Boolean(), nullable=True, server_default=sa.true()))
    op.add_column('diagnoses', sa.Column('confidence_level', sa.String(length=20), nullable=True))
    op.add_column('diagnoses', sa.Column('confidence_message', sa.Text(), nullable=True))
    op.add_column('diagnoses', sa.Column('diagnostic_trace', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('diagnoses', 'diagnostic_trace')
    op.drop_column('diagnoses', 'confidence_message')
    op.drop_column('diagnoses', 'confidence_level')
    op.drop_column('diagnoses', 'disease_supported')
    op.drop_column('diagnoses', 'plant_id_method')
    op.drop_column('diagnoses', 'plant_id_confidence')
    op.drop_column('diagnoses', 'plant_type')
    op.drop_column('diagnoses', 'plant_family')
    op.drop_column('diagnoses', 'plant_scientific_name')
    op.drop_column('diagnoses', 'plant_common_name')
    op.drop_column('diagnoses', 'subject_type')
    op.drop_column('diagnoses', 'plant_detection_confidence')
    op.drop_column('diagnoses', 'plant_detected')
    op.drop_column('diagnoses', 'image_quality_details')
