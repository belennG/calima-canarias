"""GET /episodes: every detected episode, with the islands it affected and each one's peak."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.models import Episode, EpisodeIsland

router = APIRouter()


def episode_to_dict(
    episode: Episode, islands: list[str], island_peaks: dict[str, float] | None = None
) -> dict:
    return {
        "id": episode.id,
        "start_date": episode.start_date.isoformat(),
        "end_date": episode.end_date.isoformat(),
        "peak_value": episode.peak_value,
        "peak_station_code": episode.peak_station_code,
        "islands": islands,
        # Keyed by island, e.g. {"gran_canaria": 1795.2}. Lets the Historial cards colour
        # each island by its own peak without loading every episode's measurements.
        "island_peaks": island_peaks or {},
        # "provisional" when the episode uses EEA readings that are not validated yet.
        "data_status": episode.data_status.value,
    }


@router.get("/episodes")
def list_episodes(db: Session = Depends(get_db)) -> dict:
    episodes = db.execute(select(Episode).order_by(Episode.start_date.desc())).scalars().all()
    island_rows = db.execute(
        select(EpisodeIsland.episode_id, EpisodeIsland.island, EpisodeIsland.peak_value)
    ).all()

    islands_by_episode: dict[int, list[str]] = {}
    peaks_by_episode: dict[int, dict[str, float]] = {}
    for episode_id, island, peak_value in island_rows:
        islands_by_episode.setdefault(episode_id, []).append(island.value)
        if peak_value is not None:
            peaks_by_episode.setdefault(episode_id, {})[island.value] = peak_value

    return {
        "episodes": [
            episode_to_dict(
                episode,
                islands_by_episode.get(episode.id, []),
                peaks_by_episode.get(episode.id, {}),
            )
            for episode in episodes
        ]
    }
