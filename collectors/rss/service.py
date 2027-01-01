from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from collectors.rss.client import fetch_feed
from collectors.rss.parser import parse_feed_with_stats
from database.models import Article, CollectionLog, Source
from database.session import get_session


def utc_now():
    return datetime.now(UTC)


@dataclass
class CollectionResult:
    source_id: int
    status: str
    items_found: int = 0
    items_new: int = 0
    items_duplicate: int = 0
    items_ignored: int = 0
    not_modified: bool = False
    error_message: str | None = None


def collect_source(source_id: int) -> CollectionResult:

    with get_session() as session:
        source = session.get(Source, source_id)

        if source is None:
            raise ValueError(f"Fonte não encontrada: {source_id}")

        if not source.is_active:
            raise ValueError(f"Fonte desativada: {source.name}")

        log = CollectionLog(
            source_id=source.id,
            status="running",
        )

        session.add(log)
        session.commit()

        log_id = log.id

        feed_url = source.feed_url
        etag = source.etag
        last_modified = source.last_modified

        try:
            response = fetch_feed(
                feed_url,
                etag=etag,
                last_modified=last_modified,
            )

            if response.not_modified:
                finished = utc_now()

                log.status = "success"
                log.finished_at = finished

                source.last_checked_at = finished
                source.last_success_at = finished

                session.commit()

                return CollectionResult(
                    source_id=source_id,
                    status="success",
                    not_modified=True,
                )

            source.etag = response.etag or source.etag
            source.last_modified = response.last_modified or source.last_modified

            parse_result = parse_feed_with_stats(response.content)

            new_count = 0
            duplicate_count = 0
            processed_urls = set()

            for item in parse_result.articles:
                if item.url in processed_urls:
                    duplicate_count += 1
                    continue

                processed_urls.add(item.url)

                existing = session.scalar(
                    select(Article.id).where(
                        Article.source_id == source_id,
                        Article.url == item.url,
                    )
                )

                if existing is not None:
                    duplicate_count += 1
                    continue

                article = Article(
                    source_id=source_id,
                    external_id=item.external_id,
                    title=item.title,
                    url=item.url,
                    summary=item.summary,
                    content=item.content,
                    author=item.author,
                    language=item.language,
                    published_at=item.published_at,
                    content_hash=item.content_hash,
                )

                session.add(article)
                new_count += 1

            finished = utc_now()

            log.status = "success"
            log.items_found = parse_result.items_found
            log.items_new = new_count
            log.items_duplicate = duplicate_count
            log.items_ignored = parse_result.items_ignored
            log.finished_at = finished

            source.last_checked_at = finished
            source.last_success_at = finished

            session.commit()

            return CollectionResult(
                source_id=source_id,
                status="success",
                items_found=parse_result.items_found,
                items_new=new_count,
                items_duplicate=duplicate_count,
                items_ignored=parse_result.items_ignored,
            )

        except Exception as exc:
            session.rollback()

            log = session.get(CollectionLog, log_id)
            source = session.get(Source, source_id)

            finished = utc_now()

            log.status = "error"
            log.finished_at = finished
            log.error_message = str(exc)[:4000]

            source.last_checked_at = finished

            session.commit()

            return CollectionResult(
                source_id=source_id,
                status="error",
                error_message=str(exc),
            )
