"""drop official_episodes table

Revision ID: 25ad86151463
Revises: 7d2e9a1c4b60
Create Date: 2026-12-09 14:13:33.488752

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '25ad86151463'
down_revision: Union[str, Sequence[str], None] = '7d2e9a1c4b60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Nothing ever read or wrote this table, and it is empty. The comparison with the
    # MITECO/CSIC record it was meant for is phase 2 and will get its own design (see
    # docs/decisions.md). Dropping a table does not drop its enum type, so that goes too.
    op.drop_table('official_episodes')
    op.execute('DROP TYPE dusttype')


def downgrade() -> None:
    """Downgrade schema."""
    # Creating the table creates the dusttype enum with it.
    op.create_table(
        'official_episodes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('region', sa.String(), nullable=False),
        sa.Column(
            'dust_type',
            sa.Enum('AFRICAN', 'BIOMASS_BURNING', 'EUROPEAN_SULFATE', name='dusttype'),
            nullable=False,
        ),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('source_report', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
