"""Downloads the EEA's up-to-date (unverified, near-real-time) PM10 parquet files for
the Canary Islands stations, one file per station - the download step that
ingest_measurements_up_to_date (see ingestion/cli.py) reads from afterwards.

Always re-downloads and overwrites every file instead of skipping ones that already
exist: "up to date" means the file's own content changes every time the EEA gets a new
hour of data, so a file that "already exists" is exactly the one that is stale and
needs refreshing. Idempotent here means "running it twice in a row gives the same
result" (the latest snapshot), not "never touch a file twice."
"""

import logging
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

API = "https://eeadmz1-downloads-api-appservice.azurewebsites.net"
REPO_ROOT = Path(__file__).resolve().parents[4]
OUTPUT_FOLDER = REPO_ROOT / "data" / "raw" / "eea_pm10_utd"
CANARIAS_PREFIXES = ("35", "38")  # province codes: 35 = Las Palmas, 38 = Santa Cruz de Tenerife

logger = logging.getLogger(__name__)


def canarias_download_urls() -> pd.DataFrame:
    """Every Canarias PM10 station's up-to-date parquet URL, from the EEA download API.

    dataset=1 is the E2a (up-to-date, unverified) stream - confirmed in
    spikes/05_eea_up_to_date.ipynb, where every row it returns has Verification=3.
    """
    body = {
        "countries": ["ES"],
        "cities": [],
        "pollutants": ["PM10"],
        "dataset": 1,
        "source": "API",
    }
    response = requests.post(f"{API}/ParquetFile/urls", json=body, timeout=120)
    response.raise_for_status()

    urls = pd.read_csv(StringIO(response.content.decode("utf-8-sig")))
    station_code = urls["ParquetFileUrl"].str.split("/").str[-1].str.split("_").str[1]
    return urls[station_code.str.startswith(CANARIAS_PREFIXES)]


def download_station_file(url: str) -> Path:
    target_file = OUTPUT_FOLDER / url.split("/")[-1]

    response = requests.get(url, timeout=120)
    response.raise_for_status()

    # Download to a temporary name first, so a download cut halfway never leaves a
    # broken file at the real name for the ingestion step to pick up.
    partial_file = target_file.with_suffix(".part")
    partial_file.write_bytes(response.content)
    partial_file.rename(target_file)

    return target_file


def download_all() -> int:
    """Refreshes every Canarias station's up-to-date file. Returns how many."""
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    urls = canarias_download_urls()
    logger.info("Found %d Canarias stations", len(urls))

    for url in urls["ParquetFileUrl"]:
        target_file = download_station_file(url)
        logger.info("Saved %s", target_file.name)

    return len(urls)
