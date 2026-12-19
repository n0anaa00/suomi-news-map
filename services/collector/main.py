import json

from datetime import datetime, timezone
from pathlib import Path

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
        exist_ok=True
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            news_items,
            file,
            ensure_ascii=False,
            indent=4
        )


def main():
    print("=" * 50)
    print("SUOMI NEWS MAP - NEWS COLLECTOR")
    print("=" * 50)

    print("\n[1] Fetching Yle RSS feed...")

    fetched_news = fetch_news()

    print(f"Fetched: {len(fetched_news)} news items")

    print("\n[2] Loading existing news...")

    existing_news = load_existing_news()

    existing_ids = {
        item["id"] for item in existing_news
    }

    print(f"Existing: {len(existing_news)} news items")

    print("\n[3] Normalizing and deduplicating...")

    collected_at = datetime.now(timezone.utc)

    new_items = []

    for item in fetched_news:

        if item["id"] in existing_ids:
            continue

        news_item = NewsItem(
            **item,
            collected_at=collected_at
        )

        
        new_items.append(
            news_item.model_dump(mode="json")
        )

        existing_ids.add(item["id"])

    print(f"New items: {len(new_items)}")
    print(f"Duplicates: {len(fetched_news) - len(new_items)}")

    print("\n[4] Saving news...")

    all_news = existing_news + new_items

    save_news(all_news)

    print(f"Total stored: {len(all_news)}")
    print(f"Output: {OUTPUT_FILE}")

    print("\nCollector finished successfully.")


if __name__ == "__main__":
    main()