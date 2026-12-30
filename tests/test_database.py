from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from database.base import Base
from database.models import Article, CollectionLog, Source


def test_database_tables_created(tmp_path):
    database_file = tmp_path / "test.db"
    test_engine = create_engine(f"sqlite:///{database_file}")

    Base.metadata.create_all(test_engine)

    inspector = inspect(test_engine)
    tables = set(inspector.get_table_names())

    assert tables == {
        "sources",
        "articles",
        "collection_logs",
    }

    test_engine.dispose()


def test_source_article_and_log_relationship(tmp_path):
    database_file = tmp_path / "test.db"
    test_engine = create_engine(f"sqlite:///{database_file}")

    Base.metadata.create_all(test_engine)

    with Session(test_engine) as session:
        source = Source(
            name="Fonte de teste",
            feed_url="https://example.com/feed.xml",
            connector_type="rss",
        )

        session.add(source)
        session.flush()

        article = Article(
            source=source,
            title="Notícia de teste",
            url="https://example.com/noticia-1",
            summary="Resumo de teste.",
        )

        log = CollectionLog(
            source=source,
            status="success",
            items_found=1,
            items_new=1,
        )

        session.add_all([article, log])
        session.commit()

        assert len(source.articles) == 1
        assert source.articles[0].title == "Notícia de teste"

        assert len(source.collection_logs) == 1
        assert source.collection_logs[0].items_new == 1

    test_engine.dispose()
