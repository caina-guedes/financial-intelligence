from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import collectors.rss.service as rss_service
import database.session as database_session
from collectors.rss.client import FeedResponse
from database.base import Base
from database.models import Article, CollectionLog, Source

SAMPLE_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Financial Test</title>
        <language>pt-BR</language>
        <item>
            <title>Noticia economica de teste</title>
            <link>https://example.com/news/1</link>
            <guid>news-001</guid>
            <description>Descricao da noticia.</description>
        </item>
    </channel>
</rss>
"""


def setup_test_database(tmp_path, monkeypatch):
    database_file = tmp_path / "service_test.db"
    test_engine = create_engine(f"sqlite:///{database_file}")

    Base.metadata.create_all(test_engine)

    TestSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    monkeypatch.setattr(
        database_session,
        "SessionLocal",
        TestSession,
    )

    with TestSession() as session:
        source = Source(
            name="Fonte de teste",
            feed_url="https://example.com/feed.xml",
            connector_type="rss",
        )
        session.add(source)
        session.commit()
        source_id = source.id

    return test_engine, source_id


def test_collect_source_saves_articles(tmp_path, monkeypatch):
    test_engine, source_id = setup_test_database(
        tmp_path,
        monkeypatch,
    )

    monkeypatch.setattr(
        rss_service,
        "fetch_feed",
        lambda url, etag=None, last_modified=None: FeedResponse(
            content=SAMPLE_FEED,
            etag='"version-1"',
            last_modified="Tue, 29 Dec 2026 12:00:00 GMT",
            not_modified=False,
        ),
    )

    result = rss_service.collect_source(source_id)

    assert result.status == "success"
    assert result.items_found == 1
    assert result.items_new == 1

    with database_session.SessionLocal() as session:
        articles = session.scalars(select(Article)).all()

        logs = session.scalars(select(CollectionLog)).all()

        assert len(articles) == 1
        assert articles[0].title == "Noticia economica de teste"

        assert len(logs) == 1
        assert logs[0].status == "success"
        assert logs[0].items_new == 1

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
            content=SAMPLE_FEED,
            etag='"version-1"',
            last_modified="Tue, 29 Dec 2026 12:00:00 GMT",
            not_modified=False,
        ),
    )

    first_result = rss_service.collect_source(source_id)
    second_result = rss_service.collect_source(source_id)

    assert first_result.items_new == 1
    assert second_result.items_found == 1
    assert second_result.items_new == 0

    with database_session.SessionLocal() as session:
        articles = session.scalars(select(Article)).all()

        logs = session.scalars(select(CollectionLog)).all()

        assert len(articles) == 1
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
                content=SAMPLE_FEED,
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
    assert first.items_new == 1

    assert second.status == "success"
    assert second.items_found == 0
    assert second.items_new == 0

    assert requests[0]["etag"] is None
    assert requests[1]["etag"] == '"version-1"'

    with database_session.SessionLocal() as session:
        source = session.get(Source, source_id)

        articles = session.scalars(select(Article)).all()

        assert source.etag == '"version-1"'
        assert len(articles) == 1

    test_engine.dispose()
