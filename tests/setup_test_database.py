from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database.session as database_session
from database.base import Base
from database.models import Source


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
