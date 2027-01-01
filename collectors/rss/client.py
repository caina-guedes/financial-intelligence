from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx
from tenacity import (
    RetryCallState,
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from config.settings import settings

USER_AGENT = "FinancialIntelligence/0.1 (financial research and news monitoring)"

RETRYABLE_STATUS_CODES = {
    408,
    425,
    429,
    500,
    502,
    503,
    504,
}


@dataclass(frozen=True, slots=True)
class FeedResponse:
    content: bytes | None
    etag: str | None
    last_modified: str | None
    not_modified: bool


def is_retryable_error(exception: BaseException) -> bool:
    if isinstance(exception, httpx.TransportError):
        return True

    if isinstance(exception, httpx.HTTPStatusError):
        return exception.response.status_code in RETRYABLE_STATUS_CODES

    return False


def get_retry_after_seconds(
    exception: BaseException,
) -> float | None:
    if not isinstance(exception, httpx.HTTPStatusError):
        return None

    value = exception.response.headers.get("Retry-After")

    if not value:
        return None

    try:
        return min(
            max(float(value), 0),
            settings.max_retry_after_seconds,
        )
    except ValueError:
        pass

    try:
        retry_date = parsedate_to_datetime(value)

        if retry_date.tzinfo is None:
            retry_date = retry_date.replace(tzinfo=UTC)

        seconds = (retry_date - datetime.now(UTC)).total_seconds()

        return min(
            max(seconds, 0),
            settings.max_retry_after_seconds,
        )

    except (TypeError, ValueError, OverflowError):
        return None


def wait_before_retry(state: RetryCallState) -> float:
    exception = None

    if state.outcome is not None:
        exception = state.outcome.exception()

    if exception is not None:
        retry_after = get_retry_after_seconds(exception)

        if retry_after is not None:
            return retry_after

    exponential_wait = wait_exponential(
        multiplier=1,
        min=1,
        max=30,
    )

    return exponential_wait(state)


@retry(
    stop=stop_after_attempt(settings.max_retries + 1),
    wait=wait_before_retry,
    retry=retry_if_exception(is_retryable_error),
    reraise=True,
)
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
