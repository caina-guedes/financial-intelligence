from datetime import UTC, datetime, timedelta

from sqlalchemy import select

import collectors.rss.service as rss_service
import database.session as database_session
import scheduler.runner as scheduler_runner
from collectors.rss.client import FeedResponse
from collectors.rss.service import CollectionResult
from database.models import CollectionLog
from scheduler.runner import is_source_due
from tests.fixtures.rss_feeds import (
    FEED_EMPTY,
)
from tests.setup_test_database import setup_test_database


def test_source_without_previous_collection_is_due():
    now = datetime.now(UTC)

    assert is_source_due(
        last_checked_at=None,
        polling_interval_seconds=300,
        now=now,
    )


def test_source_is_not_due_before_interval():
    now = datetime.now(UTC)

    last_check = now - timedelta(seconds=100)

    assert not is_source_due(
        last_checked_at=last_check,
        polling_interval_seconds=300,
        now=now,
    )


def test_source_is_due_after_interval():
    now = datetime.now(UTC)

    last_check = now - timedelta(seconds=301)

    assert is_source_due(
        last_checked_at=last_check,
        polling_interval_seconds=300,
        now=now,
    )


def test_naive_datetime_is_interpreted_as_utc():
    now = datetime(2026, 12, 30, 15, 0, 0, tzinfo=UTC)

    last_check = datetime(2026, 12, 30, 14, 55, 0)

    assert is_source_due(
        last_checked_at=last_check,
        polling_interval_seconds=300,
        now=now,
    )


def test_zero_interval_is_treated_as_one_second():
    now = datetime.now(UTC)

    last_check = now - timedelta(seconds=2)

    assert is_source_due(
        last_checked_at=last_check,
        polling_interval_seconds=0,
        now=now,
    )


def test_collect_source_with_empty_feed(
    tmp_path,
    monkeypatch,
):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    monkeypatch.setattr(
        rss_service,
        "fetch_feed",
        lambda url, etag=None, last_modified=None: FeedResponse(
            content=FEED_EMPTY,
            etag=None,
            last_modified=None,
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.status == "success"
    assert result.not_modified is False
    assert result.items_found == 0
    assert result.items_new == 0
    assert result.items_duplicate == 0
    assert result.items_ignored == 0

    with database_session.SessionLocal() as session:
        log = session.scalars(select(CollectionLog)).first()

        assert log.status == "success"
        assert log.items_found == 0
        assert log.items_new == 0
        assert log.items_duplicate == 0
        assert log.items_ignored == 0

    test_engine.dispose()


def test_scheduler_uses_standard_collection_output(
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        scheduler_runner,
        "get_due_sources",
        lambda: [2],
    )

    monkeypatch.setattr(
        scheduler_runner,
        "collect_source",
        lambda source_id: CollectionResult(
            source_id=source_id,
            status="success",
            items_found=10,
            items_new=4,
            items_duplicate=4,
            items_ignored=2,
        ),
    )

    successes, failures = scheduler_runner.run_scheduler_once()

    output = capsys.readouterr().out

    assert successes == 1
    assert failures == 0

    assert "Fonte 2: coleta concluída." in output
    assert "Notícias encontradas: 10" in output
    assert "Notícias novas:       4" in output
    assert "Notícias duplicadas:  4" in output
    assert "Notícias ignoradas:   2" in output
