import pytest
from sqlalchemy import select

import collectors.rss.service as rss_service
import database.session as database_session
from collectors.rss.client import FeedResponse
from database.models import Article, CollectionLog, Source
from tests.fixtures.rss_feeds import (
    FEED_DUPLICATED_URLS,
    FEED_TWO_ARTICLES,
    FEED_WITH_INVALID_ENTRIES,
)
from tests.setup_test_database import setup_test_database


def test_collect_source_saves_articles(tmp_path, monkeypatch):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    monkeypatch.setattr(
        rss_service,
        "fetch_feed",
        lambda url, etag=None, last_modified=None: FeedResponse(
            content=FEED_TWO_ARTICLES,
            etag='"version-1"',
            last_modified="Tue, 29 Dec 2026 12:00:00 GMT",
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.status == "success"
    assert result.items_found == 2
    assert result.items_new == 2

    with database_session.SessionLocal() as session:
        articles = session.scalars(select(Article)).all()

        logs = session.scalars(select(CollectionLog)).all()

        assert len(articles) == 2
        assert articles[0].title == "Noticia economica de teste"

        assert len(logs) == 1
        assert logs[0].status == "success"
        assert logs[0].items_new == 2

    test_engine.dispose()


def test_collect_source_does_not_duplicate_articles(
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
            content=FEED_TWO_ARTICLES,
            etag='"version-1"',
            last_modified="Tue, 29 Dec 2026 12:00:00 GMT",
            not_modified=False,
        ),
    )

    first_result = rss_service.collect_source(source_id)
    second_result = rss_service.collect_source(source_id)

    assert first_result.items_new == 2
    assert second_result.items_found == 2
    assert second_result.items_new == 0

    with database_session.SessionLocal() as session:
        articles = session.scalars(select(Article)).all()

        logs = session.scalars(select(CollectionLog)).all()

        assert len(articles) == 2
        assert len(logs) == 2

    test_engine.dispose()


def test_collect_source_records_errors(tmp_path, monkeypatch):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    def simulated_error(
        url,
        etag=None,
        last_modified=None,
    ):
        raise ConnectionError("Falha simulada de conexão")

    monkeypatch.setattr(
        rss_service,
        "fetch_feed",
        simulated_error,
    )

    result = rss_service.collect_source(source_id)

    assert result.status == "error"
    assert "Falha simulada" in result.error_message

    with database_session.SessionLocal() as session:
        logs = session.scalars(select(CollectionLog)).all()

        assert len(logs) == 1
        assert logs[0].status == "error"
        assert "Falha simulada" in logs[0].error_message

    test_engine.dispose()


def test_collect_source_uses_conditional_request(
    tmp_path,
    monkeypatch,
):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    requests = []

    def simulated_fetch(
        url,
        etag=None,
        last_modified=None,
    ):
        requests.append(
            {
                "etag": etag,
                "last_modified": last_modified,
            }
        )

        if len(requests) == 1:
            return FeedResponse(
                content=FEED_TWO_ARTICLES,
                etag='"version-1"',
                last_modified="Tue, 29 Dec 2026 12:00:00 GMT",
                not_modified=False,
            )

        return FeedResponse(
            content=None,
            etag='"version-1"',
            last_modified="Tue, 29 Dec 2026 12:00:00 GMT",
            not_modified=True,
        )

    monkeypatch.setattr(
        rss_service,
        "fetch_feed",
        simulated_fetch,
    )

    first = rss_service.collect_source(source_id)
    second = rss_service.collect_source(source_id)

    assert first.status == "success"
    assert first.items_new == 2

    assert second.status == "success"
    assert second.items_found == 0
    assert second.items_new == 0
    assert first.not_modified is False
    assert second.not_modified is True

    assert requests[0]["etag"] is None
    assert requests[1]["etag"] == '"version-1"'

    with database_session.SessionLocal() as session:
        source = session.get(Source, source_id)

        articles = session.scalars(select(Article)).all()

        assert source.etag == '"version-1"'
        assert len(articles) == 2

    test_engine.dispose()


def test_collect_source_saves_two_articles(tmp_path, monkeypatch):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    monkeypatch.setattr(
        rss_service,
        "fetch_feed",
        lambda url, etag=None, last_modified=None: FeedResponse(
            content=FEED_TWO_ARTICLES,
            etag=None,
            last_modified=None,
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.status == "success"
    assert result.items_found == 2
    assert result.items_new == 2

    with database_session.SessionLocal() as session:
        articles = session.scalars(select(Article)).all()

        assert len(articles) == 2

    test_engine.dispose()


def test_collect_source_ignores_repeated_urls_in_same_feed(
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
            content=FEED_DUPLICATED_URLS,
            etag=None,
            last_modified=None,
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.status == "success"
    assert result.items_found == 3
    assert result.items_new == 2

    with database_session.SessionLocal() as session:
        articles = session.scalars(select(Article)).all()

        assert len(articles) == 2

        urls = [article.url for article in articles]

        assert urls.count("https://example.com/news/1") == 1
        assert urls.count("https://example.com/news/2") == 1

    test_engine.dispose()


def test_collect_source_rejects_inactive_source(
    tmp_path,
    monkeypatch,
):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    with database_session.SessionLocal() as session:
        source = session.get(Source, source_id)
        source.is_active = False
        session.commit()

    with pytest.raises(ValueError, match="Fonte desativada"):
        rss_service.collect_source(source_id)

    with database_session.SessionLocal() as session:
        logs = session.scalars(select(CollectionLog)).all()

        assert len(logs) == 0

    test_engine.dispose()


def test_collect_source_rejects_nonexistent_source(
    tmp_path,
    monkeypatch,
):
    test_engine, _ = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    with pytest.raises(ValueError, match="Fonte não encontrada"):
        rss_service.collect_source(9999)

    with database_session.SessionLocal() as session:
        logs = session.scalars(select(CollectionLog)).all()

        assert len(logs) == 0

    test_engine.dispose()


def test_collect_source_counts_duplicates(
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
            content=FEED_DUPLICATED_URLS,
            etag=None,
            last_modified=None,
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.items_found == 3
    assert result.items_new == 2
    assert result.items_duplicate == 1
    assert result.items_ignored == 0

    with database_session.SessionLocal() as session:
        log = session.scalars(select(CollectionLog)).first()

        assert log.items_found == 3
        assert log.items_new == 2
        assert log.items_duplicate == 1
        assert log.items_ignored == 0

    test_engine.dispose()


def test_collect_source_counts_ignored_entries(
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
            content=FEED_WITH_INVALID_ENTRIES,
            etag=None,
            last_modified=None,
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.items_found == 4
    assert result.items_new == 1
    assert result.items_duplicate == 0
    assert result.items_ignored == 3

    with database_session.SessionLocal() as session:
        log = session.scalars(select(CollectionLog)).first()

        assert log.items_found == 4
        assert log.items_new == 1
        assert log.items_duplicate == 0
        assert log.items_ignored == 3

    test_engine.dispose()


def test_collect_source_counts_existing_articles(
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
            content=FEED_TWO_ARTICLES,
            etag=None,
            last_modified=None,
            not_modified=False,
        ),
    )

    first = rss_service.collect_source(source_id)
    second = rss_service.collect_source(source_id)

    assert first.items_new == 2

    assert second.items_found == 2
    assert second.items_new == 0
    assert second.items_duplicate == 2
    assert second.items_ignored == 0

    test_engine.dispose()
