import pytest

from collectors.rss.parser import (
    calculate_hash,
    parse_feed,
    parse_feed_with_stats,
)
from tests.fixtures.rss_feeds import (
    FEED_DUPLICATED_URLS,
    FEED_EMPTY,
    FEED_ONE_ARTICLE,
    FEED_TWO_ARTICLES,
    FEED_WITH_INVALID_ENTRIES,
    FEED_WITHOUT_OPTIONAL_FIELDS,
)


def test_parse_feed_with_stats():
    result = parse_feed_with_stats(FEED_TWO_ARTICLES)

    assert result.items_found == 2
    assert len(result.articles) == 2
    assert result.items_ignored == 0


def test_parse_feed_counts_ignored_entries():
    feed = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
        <channel>
            <title>Financial Test</title>

            <item>
                <title>Noticia valida</title>
                <link>https://example.com/news/1</link>
            </item>

            <item>
                <title></title>
                <link>https://example.com/news/2</link>
            </item>

            <item>
                <title>Noticia sem link</title>
            </item>

            <item>
                <title>Noticia com URL invalida</title>
                <link>ftp://example.com/news/4</link>
            </item>
        </channel>
    </rss>
    """

    result = parse_feed_with_stats(feed)

    assert result.items_found == 4
    assert len(result.articles) == 1
    assert result.items_ignored == 3


def test_parse_feed_remains_compatible():
    articles = parse_feed(FEED_TWO_ARTICLES)

    assert isinstance(articles, list)
    assert len(articles) == 2


def test_parse_single_article():
    result = parse_feed_with_stats(FEED_ONE_ARTICLE)

    assert result.items_found == 1
    assert len(result.articles) == 1
    assert result.items_ignored == 0


def test_parse_invalid_entries():
    result = parse_feed_with_stats(FEED_WITH_INVALID_ENTRIES)

    assert result.items_found == 4
    assert len(result.articles) == 1
    assert result.items_ignored == 3


def test_parse_empty_feed():
    result = parse_feed_with_stats(FEED_EMPTY)

    assert result.items_found == 0
    assert len(result.articles) == 0
    assert result.items_ignored == 0


def test_parse_duplicated_urls():
    result = parse_feed_with_stats(FEED_DUPLICATED_URLS)

    assert result.items_found == 3
    assert len(result.articles) == 3
    assert result.items_ignored == 0

    urls = [article.url for article in result.articles]

    assert urls.count("https://example.com/news/1") == 2
    assert urls.count("https://example.com/news/2") == 1


def test_parse_without_optional_fields():
    result = parse_feed_with_stats(FEED_WITHOUT_OPTIONAL_FIELDS)

    assert len(result.articles) == 1

    article = result.articles[0]

    assert article.title == "Noticia sem dados opcionais"
    assert article.summary is None
    assert article.content is None
    assert article.author is None
    assert article.published_at is None


def test_parse_malformed_feed_without_entries():
    malformed_feed = b"<rss><channel><item>"

    with pytest.raises(ValueError, match="Feed inválido"):
        parse_feed_with_stats(malformed_feed)


def test_calculate_hash_consistency():
    first_hash = calculate_hash(
        "Noticia teste",
        "Descricao",
        None,
    )

    second_hash = calculate_hash(
        "Noticia teste",
        "Descricao",
        None,
    )

    assert first_hash == second_hash
    assert len(first_hash) == 64


def test_calculate_hash_changes_with_content():
    first_hash = calculate_hash(
        "Noticia teste",
        "Descricao A",
        None,
    )

    second_hash = calculate_hash(
        "Noticia teste",
        "Descricao B",
        None,
    )

    assert first_hash != second_hash
