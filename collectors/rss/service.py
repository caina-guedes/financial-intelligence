from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from collectors.rss.client import fetch_feed
from collectors.rss.parser import parse_feed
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

            finished = utc_now()

            if response.not_modified:
                log.status = "success"
                log.items_found = 0
                log.items_new = 0
                log.finished_at = finished

                source.last_checked_at = finished
                source.last_success_at = finished

                session.commit()

                return CollectionResult(
                    source_id=source_id,
                    status="success",
                    items_found=0,
                    items_new=0,
                )

            source.etag = response.etag or source.etag
            source.last_modified = response.last_modified or source.last_modified

            articles = parse_feed(response.content)

            new_count = 0
            processed_urls = set()

            for item in articles:
                if item.url in processed_urls:
                    continue

                processed_urls.add(item.url)

                existing = session.scalar(
                    select(Article.id).where(
                        Article.source_id == source_id,
                        Article.url == item.url,
                    )
                )

                if existing is not None:
                    print(f"Artigo já existe: {item.url}")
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
            log.items_found = len(articles)
            log.items_new = new_count
            log.finished_at = finished

            source.last_checked_at = finished
            source.last_success_at = finished

            session.commit()

            return CollectionResult(
                source_id=source_id,
                status="success",
                items_found=len(articles),
                items_new=new_count,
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
