from collectors.rss.parser import (
    clean_text,
    normalize_url,
    parse_feed,
)

SAMPLE_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Financial Test</title>
        <language>pt-BR</language>

        <item>
            <title>Noticia economica de teste</title>
            <link>https://example.com/news/1#section</link>
            <guid>news-001</guid>
            <description>Descricao da noticia.</description>
            <pubDate>Tue, 29 Dec 2026 12:00:00 GMT</pubDate>
        </item>

        <item>
            <title>Outra noticia</title>
            <link>https://example.com/news/2</link>
            <description>Segunda descricao.</description>
        </item>
    </channel>
</rss>
"""


def test_clean_text():
    result = clean_text("<p>Mercado <b>financeiro</b></p>")

    assert result == "Mercado financeiro"


def test_normalize_url():
    result = normalize_url("HTTPS://Example.COM/news/1#section")

    assert result == "https://example.com/news/1"


def test_invalid_url():
    assert normalize_url("ftp://example.com/file") is None


def test_parse_feed():
    articles = parse_feed(SAMPLE_FEED)

    assert len(articles) == 2

    first = articles[0]

    assert first.title == "Noticia economica de teste"
    assert first.url == "https://example.com/news/1"
    assert first.external_id == "news-001"
    assert first.summary == "Descricao da noticia."
    assert first.language == "pt-BR"
    assert first.published_at is not None
    assert first.published_at.utcoffset().total_seconds() == 0
    assert len(first.content_hash) == 64


def test_missing_publication_date():
    articles = parse_feed(SAMPLE_FEED)

    second = articles[1]

    assert second.published_at is None
