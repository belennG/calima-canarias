"""add partial index for latest valid measurement per station

Revision ID: ab3e4d9ca333
Revises: c5c3bb265a77
Create Date: 2026-12-02 14:02:17.974718

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ab3e4d9ca333'
down_revision: Union[str, Sequence[str], None] = 'c5c3bb265a77'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # CONCURRENTLY, not a plain CREATE INDEX: `measurements` has ~5.8M rows and a cron
    # that writes to it hourly in production - a plain index build holds an exclusive
    # lock for as long as that takes, blocking every read and write meanwhile.
    # CONCURRENTLY builds it without that lock, at the cost of needing to run outside
    # this migration's transaction (autocommit_block).
    with op.get_context().autocommit_block():
        op.create_index(
            'ix_measurements_station_latest_valid',
            'measurements',
            ['station_code', sa.literal_column('start_utc DESC')],
            unique=False,
            postgresql_where=sa.text('value IS NOT NULL'),
            postgresql_concurrently=True,
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.get_context().autocommit_block():
        op.drop_index(
            'ix_measurements_station_latest_valid',
            table_name='measurements',
            postgresql_concurrently=True,
        )
