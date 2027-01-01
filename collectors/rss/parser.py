import calendar
import hashlib
import html
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

import feedparser

from collectors.base import CollectedArticle


@dataclass(frozen=True, slots=True)
class FeedParseResult:
    articles: list[CollectedArticle]
    items_found: int
    items_ignored: int


def clean_text(value: str | None) -> str | None:
    if not value:
        return None

    value = re.sub(r"<[^>]*>", " ", value)
    value = html.unescape(value)
    value = re.sub(r"\s+", " ", value)

    return value.strip() or None


def normalize_url(url: str) -> str | None:
    try:
        parsed = urlsplit(url.strip())

        if parsed.scheme.lower() not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        return urlunsplit(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path,
                parsed.query,
                "",
            )
        )

    except ValueError:
        return None


def parse_date(entry) -> datetime | None:
    date_tuple = entry.get("published_parsed") or entry.get("updated_parsed")

    if not date_tuple:
        return None

    timestamp = calendar.timegm(date_tuple)

    return datetime.fromtimestamp(timestamp, tz=UTC)


def calculate_hash(
    title: str,
    summary: str | None,
    content: str | None,
) -> str:
    raw = "\n".join(
        [
            title,
            summary or "",
            content or "",
        ]
    )

    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def parse_feed_with_stats(raw_content: bytes) -> FeedParseResult:
    parsed = feedparser.parse(raw_content)

    if parsed.bozo:
        if not parsed.entries:
            raise ValueError(f"Feed inválido: {parsed.bozo_exception}")
        else:
            raise ValueError(
                f"Feed inválido com problemas de parsing: {parsed.bozo_exception}"
            )

    articles = []
    items_found = len(parsed.entries)

    feed_language = parsed.feed.get("language")

    for entry in parsed.entries:
        title = clean_text(entry.get("title"))

        if not title:
            continue

        raw_url = entry.get("link")

        if not raw_url:
            continue

        url = normalize_url(raw_url)

        if not url:
            continue

        summary = clean_text(entry.get("summary"))

        content = None

        contents = entry.get("content", [])

        if contents:
            content = clean_text(contents[0].get("value"))

        author = clean_text(entry.get("author"))

        language = entry.get("language") or feed_language

        published_at = parse_date(entry)

        content_hash = calculate_hash(
            title,
            summary,
            content,
        )

        article = CollectedArticle(
            title=title,
            url=url,
            external_id=entry.get("id"),
            summary=summary,
            content=content,
            author=author,
            language=language,
            published_at=published_at,
            content_hash=content_hash,
        )

        articles.append(article)

    return FeedParseResult(
        articles=articles,
        items_found=items_found,
        items_ignored=items_found - len(articles),
    )


def parse_feed(raw_content: bytes) -> list[CollectedArticle]:
    return parse_feed_with_stats(raw_content).articles
