from dataclasses import dataclass

import httpx

from config.settings import settings

USER_AGENT = "FinancialIntelligence/0.1 (financial research and news monitoring)"


@dataclass(frozen=True, slots=True)
class FeedResponse:
    content: bytes | None
    etag: str | None
    last_modified: str | None
    not_modified: bool


def fetch_feed(
    url: str,
    etag: str | None = None,
    last_modified: str | None = None,
) -> FeedResponse:

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": (
            "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"
        ),
    }

    if etag:
        headers["If-None-Match"] = etag

    if last_modified:
        headers["If-Modified-Since"] = last_modified

    with httpx.Client(
        timeout=settings.request_timeout,
        follow_redirects=True,
        headers=headers,
    ) as client:
        response = client.get(url)

        if response.status_code == 304:
            return FeedResponse(
                content=None,
                etag=response.headers.get("ETag") or etag,
                last_modified=(response.headers.get("Last-Modified") or last_modified),
                not_modified=True,
            )

        response.raise_for_status()

        return FeedResponse(
            content=response.content,
            etag=response.headers.get("ETag"),
            last_modified=response.headers.get("Last-Modified"),
            not_modified=False,
        )
