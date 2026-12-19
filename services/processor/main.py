
import json

from pathlib import Path

from services.processor.locations import find_locations, MUNICIPALITIES


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "news.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "news.json"


def load_news():
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_news(news_items):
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


def process_news(news_items):
    processed_items = []

    for item in news_items:
        searchable_text = " ".join(
            filter(
                None,
                [
                    item.get("title"),
                    item.get("summary")
                ]
            )
        )

        locations = find_locations(searchable_text)

        processed_item = {
            **item,
            "locations": locations,
            "primary_location": (
                locations[0]["municipality"]
                if locations
                else None
            ),
            "location_status": (
                "identified"
                if locations
                else "not_identified"
            )
        }

        # Remove fields from the previous processor version.
        processed_item.pop("location", None)
        processed_item.pop("location_confidence", None)

        processed_items.append(processed_item)

    return processed_items


def main():
    print("=" * 50)
    print("SUOMI NEWS MAP - NEWS PROCESSOR")
    print("=" * 50)

    print("\n[1] Loading municipality database...")
    print(f"Municipalities available: {len(MUNICIPALITIES)}")

    print("\n[2] Loading raw news...")

    news_items = load_news()

    print(f"Loaded: {len(news_items)} news items")

    print("\n[3] Identifying Finnish locations...")

    processed_items = process_news(news_items)

    located = [
        item for item in processed_items
        if item["locations"]
    ]

    total_location_matches = sum(
        len(item["locations"])
        for item in processed_items
    )

    print(f"News with locations: {len(located)}")
    print(f"News without locations: {len(processed_items) - len(located)}")
    print(f"Total location matches: {total_location_matches}")

    print("\n[4] Saving processed news...")

    save_news(processed_items)

    print(f"Output: {OUTPUT_FILE}")

    print("\nProcessor finished successfully.")


if __name__ == "__main__":
    main()
