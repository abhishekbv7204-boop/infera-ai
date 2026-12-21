"""add_conversation_documents_and_message_attachments

Revision ID: a58c1f9d4b2e
Revises: 4465f6e14107
Create Date: 2026-11-02 21:20:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector


# revision identifiers, used by Alembic.
revision: str = 'a58c1f9d4b2e'
down_revision: Union[str, Sequence[str], None] = '4465f6e14107'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    existing_tables = inspector.get_table_names()

    # 1. conversation_documents association table
    if 'conversation_documents' not in existing_tables:
        op.create_table(
            'conversation_documents',
            sa.Column('conversation_id', sa.String(), sa.ForeignKey('conversations.id', ondelete='CASCADE'), primary_key=True),
            sa.Column('document_id', sa.String(), sa.ForeignKey('documents.id', ondelete='CASCADE'), primary_key=True)
        )
        op.create_index(op.f('ix_conversation_documents_conversation_id'), 'conversation_documents', ['conversation_id'])
        op.create_index(op.f('ix_conversation_documents_document_id'), 'conversation_documents', ['document_id'])

    # 2. Add attachments column to messages if missing
    message_columns = [c['name'] for c in inspector.get_columns('messages')]
    if 'attachments' not in message_columns:
        op.add_column('messages', sa.Column('attachments', sa.JSON(), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    existing_tables = inspector.get_table_names()

    if 'conversation_documents' in existing_tables:
        op.drop_table('conversation_documents')

    # SQLite does not support drop column directly without batch mode,
    # so we leave the nullable attachments column if downgraded.

