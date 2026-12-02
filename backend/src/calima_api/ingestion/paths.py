"""Where ingestion commands read and write raw downloaded files.

Defaults to <repo-root>/data, which only exists when this code runs from a full git
checkout (local dev: backend/ sits next to data/, spikes/, frontend/). The production
Docker image's build context is just backend/, so none of that exists inside the
container - there, CALIMA_DATA_DIR points at a volume-backed path instead (see
docker-compose.prod.yml).
"""

import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[4]
DATA_DIR = Path(os.environ.get("CALIMA_DATA_DIR", _REPO_ROOT / "data"))
