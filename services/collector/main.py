
import json
import re

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import (
    parse_qsl,
    urlencode,
    urlsplit,
    urlunsplit,
)

from services.collector.models import NewsItem
from services.collector.sources.yle import fetch_news


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_FILE = PROJECT_ROOT / "data" / "raw" / "news.json"


def load_existing_news() -> list[dict]:
    """Load previously collected news."""

    if not OUTPUT_FILE.exists():
        return []

    with OUTPUT_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_news(news_items: list[dict]) -> None:
    """Save collected news as JSON."""

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            news_items,
            file,
            ensure_ascii=False,
            indent=4,
        )


def normalize_url(url: str | None) -> str:
    """Normalize URLs by removing tracking parameters and fragments."""

    if not url:
        return ""

    parsed = urlsplit(url.strip())

    hostname = (parsed.hostname or "").lower()

    if hostname.startswith("www."):
        hostname = hostname[4:]

    path = parsed.path.rstrip("/")

    # Remove common tracking parameters.
    ignored_parameters = {
        "origin",
        "fbclid",
        "gclid",
    }

    query_parameters = [
        (key, value)
        for key, value in parse_qsl(
            parsed.query,
            keep_blank_values=True,
        )
        if not (
            key.lower().startswith("utm_")
            or key.lower() in ignored_parameters
        )
    ]

    query = urlencode(sorted(query_parameters))

    return urlunsplit((
        "https",
        hostname,
        path,
        query,
        "",
    ))


def normalize_title(title: str | None) -> str:
    """Normalize titles for exact duplicate detection."""

    if not title:
        return ""

    title = title.casefold()

    # Remove punctuation and normalize whitespace.
    title = re.sub(r"[^\w\s]", " ", title, flags=re.UNICODE)
    title = re.sub(r"\s+", " ", title)

    return title.strip()


def get_duplicate_keys(item: dict) -> set[tuple]:
    """Create identifiers used for duplicate detection."""

    keys = set()

    item_id = item.get("id")

    if item_id:
        keys.add(("id", item_id))

    url = normalize_url(item.get("url"))

    if url:
        keys.add(("url", url))

    title = normalize_title(item.get("title"))
    source = (item.get("source") or "").casefold()

    if title:
        keys.add(("title", source, title))

    return keys


def main():
    print("=" * 50)
    print("SUOMI NEWS MAP - NEWS COLLECTOR")
    print("=" * 50)

    print("\n[1] Fetching Yle RSS feed...")

    fetched_news = fetch_news()

    print(f"Fetched: {len(fetched_news)} news items")

    print("\n[2] Loading existing news...")

    existing_news = load_existing_news()

    print(f"Existing: {len(existing_news)} news items")

    print("\n[3] Removing existing duplicates...")

    unique_news = []
    known_keys = set()

    existing_duplicates = 0

    # Clean the existing dataset first.
    for item in existing_news:
        duplicate_keys = get_duplicate_keys(item)

        if duplicate_keys & known_keys:
            existing_duplicates += 1
            continue

        unique_news.append(item)
        known_keys.update(duplicate_keys)

    print(f"Existing duplicates removed: {existing_duplicates}")
    print(f"Unique existing news: {len(unique_news)}")

    print("\n[4] Normalizing and deduplicating fetched news...")

    collected_at = datetime.now(timezone.utc)

    new_items = []
    fetched_duplicates = 0

    for item in fetched_news:

        duplicate_keys = get_duplicate_keys(item)

        if duplicate_keys & known_keys:
            fetched_duplicates += 1
            continue

        news_item = NewsItem(
            **item,
            collected_at=collected_at,
        )

        normalized_item = news_item.model_dump(mode="json")

        new_items.append(normalized_item)
        known_keys.update(duplicate_keys)

    print(f"New items: {len(new_items)}")
    print(f"Fetched duplicates: {fetched_duplicates}")

    print("\n[5] Saving cleaned news...")

    all_news = unique_news + new_items

    save_news(all_news)

    print(f"Existing duplicates removed: {existing_duplicates}")
    print(f"Fetched duplicates skipped: {fetched_duplicates}")
    print(f"Total stored: {len(all_news)}")
    print(f"Output: {OUTPUT_FILE}")

    print("\nCollector finished successfully.")


if __name__ == "__main__":
    main()
