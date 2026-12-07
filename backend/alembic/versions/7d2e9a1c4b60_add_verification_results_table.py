"""add verification_results table

Revision ID: 7d2e9a1c4b60
Revises: 4c12c4701440
Create Date: 2026-12-07 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '7d2e9a1c4b60'
down_revision: Union[str, Sequence[str], None] = '4c12c4701440'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Empty at first: the API computes and stores a set the first time it is asked for
    # one, and the CAMS cron job recomputes all of them daily after that.
    op.create_table(
        'verification_results',
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('computed_at', sa.DateTime(), nullable=False),
        sa.Column('rows', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint('name'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('verification_results')
