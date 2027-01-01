from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


def utc_now():
    return datetime.now(UTC)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(200))
    feed_url: Mapped[str] = mapped_column(String(2048), unique=True, index=True)

    homepage_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    connector_type: Mapped[str] = mapped_column(String(30), default="rss")

    language: Mapped[str] = mapped_column(String(10), default="pt-BR")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    polling_interval_seconds: Mapped[int] = mapped_column(Integer, default=300)

    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    last_success_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    etag: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    last_modified: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    articles: Mapped[list["Article"]] = relationship(back_populates="source")

    collection_logs: Mapped[list["CollectionLog"]] = relationship(
        back_populates="source"
    )


class Article(Base):
    __tablename__ = "articles"

    __table_args__ = (
        UniqueConstraint(
            "source_id",
            "url",
            name="uq_article_source_url",
        ),
        Index("ix_articles_published_at", "published_at"),
        Index("ix_articles_content_hash", "content_hash"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    source_id: Mapped[int] = mapped_column(
        ForeignKey("sources.id"),
        nullable=False,
        index=True,
    )

    external_id: Mapped[str | None] = mapped_column(String(500), nullable=True)

    title: Mapped[str] = mapped_column(String(1000))

    url: Mapped[str] = mapped_column(String(2048))

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    content: Mapped[str | None] = mapped_column(Text, nullable=True)

    author: Mapped[str | None] = mapped_column(String(300), nullable=True)

    language: Mapped[str | None] = mapped_column(String(10), nullable=True)

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    source: Mapped["Source"] = relationship(back_populates="articles")


class CollectionLog(Base):
    __tablename__ = "collection_logs"

    __table_args__ = (
        CheckConstraint(
            "status IN ('running', 'success', 'error')",
            name="ck_collection_log_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    source_id: Mapped[int] = mapped_column(
        ForeignKey("sources.id"),
        nullable=False,
        index=True,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    status: Mapped[str] = mapped_column(String(20), default="running")

    items_found: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    items_new: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    items_duplicate: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    items_ignored: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    source: Mapped["Source"] = relationship(back_populates="collection_logs")
