"""add peak_value to episode_islands

Revision ID: 4c12c4701440
Revises: ab3e4d9ca333
Create Date: 2026-12-07 14:46:55.991067

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4c12c4701440'
down_revision: Union[str, Sequence[str], None] = 'ab3e4d9ca333'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Nullable: existing rows have no value until detection runs again
    # (`calima-ingest detect-episodes`), and the API leaves a missing island out of
    # island_peaks rather than failing. Adding a nullable column without a default is a
    # metadata-only change in PostgreSQL, so it doesn't rewrite or lock the table for long.
    op.add_column('episode_islands', sa.Column('peak_value', sa.Float(), nullable=True))

    # Fill it in for the episodes already saved, with the same rule detection uses
    # (_island_peaks in episodes/detection.py): the highest daily mean at any station on
    # the island, within the island's own dates, counting only days with at least 18 valid
    # hours (MIN_VALID_HOURS). Re-running detection would do the same, but would also
    # re-detect every episode from whatever data is loaded now.
    #
    # LATERAL runs the inner query once per (island, station), so each one reads only its
    # few days through the (station_code, start_utc) index. A plain join made PostgreSQL
    # read every measurement and filter by date afterwards: ~17 s instead of ~1.5 s.
    op.execute(
        '''
        UPDATE episode_islands AS target
        SET peak_value = peaks.peak_value
        FROM (
            SELECT episode_island.episode_id, episode_island.island,
                   max(daily.daily_mean) AS peak_value
            FROM episode_islands AS episode_island
            JOIN stations AS station ON station.island = episode_island.island
            CROSS JOIN LATERAL (
                SELECT avg(measurement.value) AS daily_mean
                FROM measurements AS measurement
                WHERE measurement.station_code = station.station_code
                  AND measurement.value IS NOT NULL
                  AND measurement.start_utc >= episode_island.start_date
                  AND measurement.start_utc < episode_island.end_date + 1
                GROUP BY measurement.start_utc::date
                HAVING count(measurement.value) >= 18
            ) AS daily
            GROUP BY episode_island.episode_id, episode_island.island
        ) AS peaks
        WHERE target.episode_id = peaks.episode_id
          AND target.island = peaks.island
        '''
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('episode_islands', 'peak_value')
