FEED_TWO_ARTICLES = b"""<?xml version="1.0" encoding="UTF-8"?>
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


FEED_ONE_ARTICLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Financial Test</title>
        <item>
            <title>Uma noticia de teste</title>
            <link>https://example.com/news/1</link>
            <guid>news-001</guid>
        </item>
    </channel>
</rss>
"""


FEED_WITH_INVALID_ENTRIES = b"""<?xml version="1.0" encoding="UTF-8"?>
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


FEED_EMPTY = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Feed vazio</title>
    </channel>
</rss>
"""


FEED_DUPLICATED_URLS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Feed com URLs repetidas</title>

        <item>
            <title>Primeira noticia</title>
            <link>https://example.com/news/1</link>
        </item>

        <item>
            <title>Segunda noticia</title>
            <link>https://example.com/news/1</link>
        </item>

        <item>
            <title>Terceira noticia</title>
            <link>https://example.com/news/2</link>
        </item>
    </channel>
</rss>
"""


FEED_WITHOUT_OPTIONAL_FIELDS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Feed sem campos opcionais</title>

        <item>
            <title>Noticia sem dados opcionais</title>
            <link>https://example.com/news/1</link>
        </item>
    </channel>
</rss>
"""


FEED_MALFORMED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Feed quebrado</title>
        <item>
            <title>Noticia sem fechamento
            <link>https://example.com/news/1</link>
        </item>
    </channel>
</rss>
"""


# SAMPLE_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
# <rss version="2.0">
#     <channel>
#         <title>Financial Test</title>
#         <language>pt-BR</language>

#         <item>
#             <title>Noticia economica de teste</title>
#             <link>https://example.com/news/1#section</link>
#             <guid>news-001</guid>
#             <description>Descricao da noticia.</description>
#             <pubDate>Tue, 29 Dec 2026 12:00:00 GMT</pubDate>
#         </item>

#         <item>
#             <title>Outra noticia</title>
#             <link>https://example.com/news/2</link>
#             <description>Segunda descricao.</description>
#         </item>
#     </channel>
# </rss>
# """
