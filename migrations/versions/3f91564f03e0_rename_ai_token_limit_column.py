"""rename ai token limit column

Revision ID: 3f91564f03e0
Revises: ed6acedc2cc4
Create Date: 2026-08-22 11:25:03.022639

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '3f91564f03e0'
down_revision: Union[str, Sequence[str], None] = 'ed6acedc2cc4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Rename the existing column instead of dropping it.
    # This preserves any token-limit values already stored.
    op.alter_column(
        "plans",
        "ai_token_limits",
        new_column_name="ai_token_limit",
    )

    # Make subscription timestamps timezone-aware.
    op.alter_column(
        "subscriptions",
        "current_period_start",
        existing_type=postgresql.TIMESTAMP(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=True,
    )

    op.alter_column(
        "subscriptions",
        "current_period_end",
        existing_type=postgresql.TIMESTAMP(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=True,
    )

    op.alter_column(
        "subscriptions",
        "created_at",
        existing_type=postgresql.TIMESTAMP(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema."""

    # Restore the original column name.
    op.alter_column(
        "plans",
        "ai_token_limit",
        new_column_name="ai_token_limits",
    )

    # Restore the original timestamp types.
    op.alter_column(
        "subscriptions",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(),
        existing_nullable=False,
    )

    op.alter_column(
        "subscriptions",
        "current_period_end",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(),
        existing_nullable=True,
    )

    op.alter_column(
        "subscriptions",
        "current_period_start",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(),
        existing_nullable=True,
    )
