import httpx

from collectors.rss.client import (
    get_retry_after_seconds,
    is_retryable_error,
)


def make_http_error(status_code, headers=None):
    request = httpx.Request(
        "GET",
        "https://example.com/feed.xml",
    )

    response = httpx.Response(
        status_code,
        request=request,
        headers=headers,
    )

    return httpx.HTTPStatusError(
        f"HTTP {status_code}",
        request=request,
        response=response,
    )


def test_server_errors_are_retryable():
    for status_code in (408, 425, 500, 502, 503, 504):
        error = make_http_error(status_code)

        assert is_retryable_error(error)


def test_rate_limit_is_retryable():
    error = make_http_error(429)

    assert is_retryable_error(error)


def test_permanent_http_errors_are_not_retryable():
    for status_code in (400, 401, 403, 404, 422):
        error = make_http_error(status_code)

        assert not is_retryable_error(error)


def test_transport_errors_are_retryable():
    request = httpx.Request(
        "GET",
        "https://example.com/feed.xml",
    )

    error = httpx.ConnectError(
        "Falha de conexão",
        request=request,
    )

    assert is_retryable_error(error)


def test_retry_after_seconds():
    error = make_http_error(
        429,
        headers={"Retry-After": "15"},
    )

    assert get_retry_after_seconds(error) == 15


def test_retry_after_respects_configured_limit():
    error = make_http_error(
        429,
        headers={"Retry-After": "9999"},
    )

    assert get_retry_after_seconds(error) == 300


def test_invalid_retry_after_returns_none():
    error = make_http_error(
        429,
        headers={"Retry-After": "valor-invalido"},
    )

    assert get_retry_after_seconds(error) is None
