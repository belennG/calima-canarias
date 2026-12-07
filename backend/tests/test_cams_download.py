from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from calima_api.ingestion import cams_download
from calima_api.ingestion.cams_download import (
    MissingRunsError,
    download_missing_runs,
    latest_published_run_date,
    run_file,
    runs_to_download,
)


def test_before_ten_utc_the_newest_published_run_is_yesterdays():
    assert latest_published_run_date(datetime(2026, 12, 8, 9, 59, tzinfo=UTC)) == date(2026, 12, 7)


def test_from_ten_utc_the_newest_published_run_is_todays():
    assert latest_published_run_date(datetime(2026, 12, 8, 10, 0, tzinfo=UTC)) == date(2026, 12, 8)


def test_a_time_in_another_zone_is_read_in_utc():
    # 11:30 in the Canary Islands in summer (UTC+1) is 10:30 UTC: today's run is out.
    canary_summer_time = timezone(timedelta(hours=1))
    now = datetime(2026, 7, 8, 11, 30, tzinfo=canary_summer_time)
    assert latest_published_run_date(now) == date(2026, 7, 8)


def test_runs_to_download_lists_the_days_with_no_file_oldest_first(tmp_path):
    # The 2026-12-02 run is on disk; the cron then failed from the 3rd to the 7th.
    run_file(date(2026, 12, 2), tmp_path).touch()

    missing = runs_to_download(datetime(2026, 12, 8, 11, 0, tzinfo=UTC), tmp_path)

    assert missing == [date(2026, 12, day) for day in range(3, 9)]


def test_runs_to_download_never_goes_back_more_than_the_catch_up_window(tmp_path):
    missing = runs_to_download(datetime(2026, 12, 8, 11, 0, tzinfo=UTC), tmp_path)

    assert len(missing) == cams_download.CATCH_UP_DAYS
    assert missing[0] == date(2026, 12, 8) - timedelta(days=cams_download.CATCH_UP_DAYS - 1)
    assert missing[-1] == date(2026, 12, 8)


def test_runs_to_download_is_empty_when_every_recent_run_is_on_disk(tmp_path):
    for days_back in range(cams_download.CATCH_UP_DAYS):
        run_file(date(2026, 12, 8) - timedelta(days=days_back), tmp_path).touch()

    assert runs_to_download(datetime(2026, 12, 8, 11, 0, tzinfo=UTC), tmp_path) == []


def test_one_failed_day_does_not_stop_the_others_and_is_reported(monkeypatch):
    run_dates = [date(2026, 12, 3), date(2026, 12, 4), date(2026, 12, 5)]
    attempted = []

    def fake_download_run(run_date):
        attempted.append(run_date)
        if run_date == date(2026, 12, 4):
            raise RuntimeError("ADS said no")
        return run_file(run_date)

    monkeypatch.setattr(cams_download, "runs_to_download", lambda now: run_dates)
    monkeypatch.setattr(cams_download, "download_run", fake_download_run)

    with pytest.raises(MissingRunsError, match="2026-12-04"):
        download_missing_runs(datetime(2026, 12, 8, 11, 0, tzinfo=UTC))

    assert attempted == run_dates


def test_nothing_is_requested_when_nothing_is_missing(monkeypatch):
    def unexpected_download(run_date):
        raise AssertionError("download_run should not be called")

    monkeypatch.setattr(cams_download, "runs_to_download", lambda now: [])
    monkeypatch.setattr(cams_download, "download_run", unexpected_download)

    assert download_missing_runs(datetime(2026, 12, 8, 11, 0, tzinfo=UTC)) == []
