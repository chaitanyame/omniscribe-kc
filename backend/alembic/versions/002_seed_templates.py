"""Seed system templates

Revision ID: 002
Revises: 001
Create Date: 2026-01-04 22:47:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import table, column
import json

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Seed system templates
    templates_table = table('templates',
        column('id', sa.UUID),
        column('code', sa.String),
        column('name', sa.String),
        column('description', sa.String),
        column('system_prompt', sa.String),
        column('insight_config', postgresql.JSONB),
        column('sort_order', sa.Integer),
        column('is_active', sa.Boolean),
        column('created_at', sa.TIMESTAMP(timezone=True)),
        column('updated_at', sa.TIMESTAMP(timezone=True)),
    )
    
    templates = [
        {
            'code': 'meeting',
            'name': 'Meeting',
            'description': 'Extract meeting notes including summary, action items, and decisions',
            'system_prompt': 'You are an expert meeting note-taker. Analyze the transcript and extract structured insights.',
            'insight_config': json.dumps({
                'fields': [
                    {'name': 'summary', 'type': 'text', 'required': True},
                    {'name': 'action_items', 'type': 'array', 'required': True},
                    {'name': 'decisions', 'type': 'array', 'required': True},
                    {'name': 'open_questions', 'type': 'array', 'required': False}
                ]
            }),
            'sort_order': 1,
            'is_active': True,
        },
        {
            'code': 'interview',
            'name': 'Interview',
            'description': 'Extract interview notes including candidate background, skills, and concerns',
            'system_prompt': 'You are an expert interviewer. Analyze the transcript and extract structured insights.',
            'insight_config': json.dumps({
                'fields': [
                    {'name': 'background', 'type': 'text', 'required': True},
                    {'name': 'skills', 'type': 'array', 'required': True},
                    {'name': 'notable_answers', 'type': 'array', 'required': True},
                    {'name': 'concerns', 'type': 'array', 'required': False},
                    {'name': 'impression', 'type': 'text', 'required': True}
                ]
            }),
            'sort_order': 2,
            'is_active': True,
        },
        {
            'code': 'classroom',
            'name': 'Classroom',
            'description': 'Extract lecture notes including key concepts and study questions',
            'system_prompt': 'You are an expert educational note-taker. Analyze the lecture transcript and extract structured insights.',
            'insight_config': json.dumps({
                'fields': [
                    {'name': 'topic', 'type': 'text', 'required': True},
                    {'name': 'key_concepts', 'type': 'array', 'required': True},
                    {'name': 'examples', 'type': 'array', 'required': True},
                    {'name': 'summary', 'type': 'text', 'required': True},
                    {'name': 'study_questions', 'type': 'array', 'required': False}
                ]
            }),
            'sort_order': 3,
            'is_active': True,
        },
        {
            'code': 'brainstorm',
            'name': 'Brainstorm',
            'description': 'Extract brainstorming session ideas and themes',
            'system_prompt': 'You are an expert facilitator. Analyze the brainstorming transcript and extract structured insights.',
            'insight_config': json.dumps({
                'fields': [
                    {'name': 'ideas', 'type': 'array', 'required': True},
                    {'name': 'themes', 'type': 'array', 'required': True},
                    {'name': 'next_steps', 'type': 'array', 'required': True},
                    {'name': 'parking_lot', 'type': 'array', 'required': False}
                ]
            }),
            'sort_order': 4,
            'is_active': True,
        },
        {
            'code': 'general',
            'name': 'General',
            'description': 'General-purpose transcription insights',
            'system_prompt': 'You are an expert note-taker. Analyze the transcript and extract structured insights.',
            'insight_config': json.dumps({
                'fields': [
                    {'name': 'summary', 'type': 'text', 'required': True},
                    {'name': 'key_points', 'type': 'array', 'required': True},
                    {'name': 'action_items', 'type': 'array', 'required': False}
                ]
            }),
            'sort_order': 5,
            'is_active': True,
        },
    ]
    
    op.bulk_insert(templates_table, templates)


def downgrade() -> None:
    # Remove seeded templates
    op.execute("DELETE FROM templates WHERE code IN ('meeting', 'interview', 'classroom', 'brainstorm', 'general')")
