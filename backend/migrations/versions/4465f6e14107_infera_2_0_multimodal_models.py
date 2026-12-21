"""infera_2_0_multimodal_models

Revision ID: 4465f6e14107
Revises: 9915b179888a
Create Date: 2026-10-20 23:15:47.900853

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector


# revision identifiers, used by Alembic.
revision: str = '4465f6e14107'
down_revision: Union[str, Sequence[str], None] = '9915b179888a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    existing_tables = inspector.get_table_names()

    # 1. OCR Regions
    if 'ocr_regions' not in existing_tables:
        op.create_table(
            'ocr_regions',
            sa.Column('id', sa.String(), primary_key=True),
            sa.Column('document_id', sa.String(), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False),
            sa.Column('page_number', sa.Integer(), nullable=False, default=1),
            sa.Column('text', sa.Text(), nullable=False),
            sa.Column('region_type', sa.String(), default='text'),
            sa.Column('confidence', sa.Float(), default=1.0),
            sa.Column('x', sa.Float(), nullable=False),
            sa.Column('y', sa.Float(), nullable=False),
            sa.Column('width', sa.Float(), nullable=False),
            sa.Column('height', sa.Float(), nullable=False),
            sa.Column('metadata', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True)
        )
        op.create_index(op.f('ix_ocr_regions_document_id'), 'ocr_regions', ['document_id'])

    # 2. Learning Sessions
    if 'learning_sessions' not in existing_tables:
        op.create_table(
            'learning_sessions',
            sa.Column('id', sa.String(), primary_key=True),
            sa.Column('user_id', sa.String(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
            sa.Column('document_id', sa.String(), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=True),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('difficulty', sa.String(), default='intermediate'),
            sa.Column('summary', sa.Text(), nullable=True),
            sa.Column('simple_explanation', sa.Text(), nullable=True),
            sa.Column('deep_dive', sa.Text(), nullable=True),
            sa.Column('key_terms', sa.JSON(), nullable=True),
            sa.Column('real_world_examples', sa.JSON(), nullable=True),
            sa.Column('learning_sequence', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True)
        )
        op.create_index(op.f('ix_learning_sessions_user_id'), 'learning_sessions', ['user_id'])
        op.create_index(op.f('ix_learning_sessions_document_id'), 'learning_sessions', ['document_id'])

    # 3. Learning Quizzes
    if 'learning_quizzes' not in existing_tables:
        op.create_table(
            'learning_quizzes',
            sa.Column('id', sa.String(), primary_key=True),
            sa.Column('session_id', sa.String(), sa.ForeignKey('learning_sessions.id', ondelete='CASCADE'), nullable=False),
            sa.Column('question', sa.Text(), nullable=False),
            sa.Column('options', sa.JSON(), nullable=False),
            sa.Column('correct_index', sa.Integer(), nullable=False, default=0),
            sa.Column('explanation', sa.Text(), nullable=True),
            sa.Column('user_selected_index', sa.Integer(), nullable=True),
            sa.Column('is_correct', sa.Boolean(), nullable=True)
        )
        op.create_index(op.f('ix_learning_quizzes_session_id'), 'learning_quizzes', ['session_id'])

    # 4. Video Jobs
    if 'video_jobs' not in existing_tables:
        op.create_table(
            'video_jobs',
            sa.Column('id', sa.String(), primary_key=True),
            sa.Column('user_id', sa.String(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
            sa.Column('document_id', sa.String(), sa.ForeignKey('documents.id', ondelete='SET NULL'), nullable=True),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('topic', sa.String(), nullable=False),
            sa.Column('requested_duration', sa.Integer(), default=60),
            sa.Column('difficulty', sa.String(), default='intermediate'),
            sa.Column('visual_style', sa.String(), default='cosmic_dark'),
            sa.Column('status', sa.String(), default='QUEUED'),
            sa.Column('progress', sa.Integer(), default=0),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('script_text', sa.Text(), nullable=True),
            sa.Column('video_url', sa.String(), nullable=True),
            sa.Column('thumbnail_url', sa.String(), nullable=True),
            sa.Column('metadata', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True)
        )
        op.create_index(op.f('ix_video_jobs_user_id'), 'video_jobs', ['user_id'])
        op.create_index(op.f('ix_video_jobs_status'), 'video_jobs', ['status'])

    # 5. Video Scenes
    if 'video_scenes' not in existing_tables:
        op.create_table(
            'video_scenes',
            sa.Column('id', sa.String(), primary_key=True),
            sa.Column('video_job_id', sa.String(), sa.ForeignKey('video_jobs.id', ondelete='CASCADE'), nullable=False),
            sa.Column('scene_order', sa.Integer(), nullable=False, default=1),
            sa.Column('scene_type', sa.String(), default='concept'),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('narration', sa.Text(), nullable=False),
            sa.Column('on_screen_text', sa.JSON(), nullable=True),
            sa.Column('visual_description', sa.Text(), nullable=True),
            sa.Column('duration', sa.Float(), default=10.0),
            sa.Column('asset_url', sa.String(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True)
        )
        op.create_index(op.f('ix_video_scenes_video_job_id'), 'video_scenes', ['video_job_id'])

    # 6. External Recommendations
    if 'external_recommendations' not in existing_tables:
        op.create_table(
            'external_recommendations',
            sa.Column('id', sa.String(), primary_key=True),
            sa.Column('document_id', sa.String(), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=True),
            sa.Column('topic', sa.String(), nullable=False),
            sa.Column('source', sa.String(), default='youtube'),
            sa.Column('query_hash', sa.String(), nullable=False),
            sa.Column('title', sa.String(), nullable=False),
            sa.Column('url', sa.String(), nullable=False),
            sa.Column('video_id', sa.String(), nullable=True),
            sa.Column('channel_title', sa.String(), nullable=True),
            sa.Column('thumbnail_url', sa.String(), nullable=True),
            sa.Column('duration', sa.String(), nullable=True),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('relevance_score', sa.Float(), default=1.0),
            sa.Column('cached_until', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True)
        )
        op.create_index(op.f('ix_external_recommendations_topic'), 'external_recommendations', ['topic'])
        op.create_index(op.f('ix_external_recommendations_query_hash'), 'external_recommendations', ['query_hash'])


def downgrade() -> None:
    op.drop_table('external_recommendations')
    op.drop_table('video_scenes')
    op.drop_table('video_jobs')
    op.drop_table('learning_quizzes')
    op.drop_table('learning_sessions')
    op.drop_table('ocr_regions')
