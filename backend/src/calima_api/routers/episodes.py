"""GET /episodes: every detected episode, with the islands it affected."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from calima_api.database import get_db
from calima_api.models import Episode, EpisodeIsland

router = APIRouter()


def episode_to_dict(episode: Episode, islands: list[str]) -> dict:
    return {
        "id": episode.id,
        "start_date": episode.start_date.isoformat(),
        "end_date": episode.end_date.isoformat(),
        "peak_value": episode.peak_value,
        "peak_station_code": episode.peak_station_code,
        "islands": islands,
    }


@router.get("/episodes")
def list_episodes(db: Session = Depends(get_db)) -> dict:
    episodes = db.execute(select(Episode).order_by(Episode.start_date.desc())).scalars().all()
    island_rows = db.execute(select(EpisodeIsland.episode_id, EpisodeIsland.island)).all()

    islands_by_episode: dict[int, list[str]] = {}
    for episode_id, island in island_rows:
        islands_by_episode.setdefault(episode_id, []).append(island.value)

    return {
        "episodes": [
            episode_to_dict(episode, islands_by_episode.get(episode.id, []))
            for episode in episodes
        ]
    }
