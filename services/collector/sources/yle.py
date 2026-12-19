import calendar
import hashlib
import html
import re

from datetime import datetime, timezone

import feedparser
import requests


YLE_RSS_URL = "https://yle.fi/rss/uutiset/tuoreimmat"


def clean_text(value: str | None) -> str | None:
    """Remove HTML markup and normalize RSS text."""

    if not value:
        return None

    text = re.sub(r"<[^>]+>", " ", value)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)

    return text.strip() or None


def parse_published_date(entry) -> datetime | None:
    """Convert RSS publication date into UTC datetime."""

    published = (
        entry.get("published_parsed")
        or entry.get("updated_parsed")
    )

    if not published:
        return None

    timestamp = calendar.timegm(published)

    return datetime.fromtimestamp(
        timestamp,
        tz=timezone.utc
    )


def fetch_news() -> list[dict]:
    """Fetch and normalize news from Yle RSS."""

    response = requests.get(
        YLE_RSS_URL,
        headers={
            "User-Agent": "SuomiNewsMap/0.1 (news aggregation prototype)"
        },
        timeout=20
    )

    response.raise_for_status()

    feed = feedparser.parse(response.content)

    if feed.bozo and not feed.entries:
        raise ValueError(
            f"Unable to parse Yle RSS feed: {feed.bozo_exception}"
        )

    news_items = []

    for entry in feed.entries:

        title = clean_text(entry.get("title"))
        link = entry.get("link")

        if not title or not link:
            continue

        guid = entry.get("id") or link

        news_id = hashlib.sha256(
            f"yle:{guid}".encode("utf-8")
        ).hexdigest()

        news_items.append({
            "id": news_id,
            "source": "Yle",
            "title": title,
            "summary": clean_text(entry.get("summary")),
            "url": link,
            "published_at": parse_published_date(entry)
        })

    return news_items