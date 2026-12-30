from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class CollectedArticle:
    title: str
    url: str
    external_id: str | None = None
    summary: str | None = None
    content: str | None = None
    author: str | None = None
    language: str | None = None
    published_at: datetime | None = None
    content_hash: str | None = None
