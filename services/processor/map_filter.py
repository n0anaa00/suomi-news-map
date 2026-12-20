
import json
import math

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "news.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "map_news.json"


def load_processed_news() -> list[dict]:
    """Load processed news."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Processed news file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        news = json.load(file)

    if not isinstance(news, list):
        raise ValueError("Processed news must be a JSON list.")

    return news


def has_valid_coordinates(location: dict) -> bool:
    """Check whether a location has valid Finnish coordinates."""

    latitude = location.get("latitude")
    longitude = location.get("longitude")

    if (
        not isinstance(latitude, (int, float))
        or isinstance(latitude, bool)
        or not isinstance(longitude, (int, float))
        or isinstance(longitude, bool)
    ):
        return False

    if not math.isfinite(latitude) or not math.isfinite(longitude):
        return False

    # Approximate geographical bounds of Finland.
    return (
        59 <= latitude <= 71
        and 19 <= longitude <= 32
    )


def filter_locations(locations: list) -> list[dict]:
    """Keep valid Finnish municipality locations without duplicates."""

    valid_locations = []
    seen_municipalities = set()

    for location in locations:

        if not isinstance(location, dict):
            continue

        if location.get("location_level") != "municipality":
            continue

        municipality = location.get("municipality")

        if not municipality or not has_valid_coordinates(location):
            continue

        municipality_code = location.get("municipality_code")

        # Prefer municipality code as the unique identifier.
        key = (
            str(municipality_code)
            if municipality_code
            else municipality.casefold()
        )

        if key in seen_municipalities:
            continue

        seen_municipalities.add(key)
        valid_locations.append(location)

    return valid_locations


def filter_news(news_items: list[dict]) -> tuple[list[dict], dict]:
    """Create a dataset containing only map-compatible news."""

    map_news = []

    excluded_no_location = 0
    excluded_invalid_article = 0
    total_location_matches = 0

    for item in news_items:

        title = item.get("title")
        url = item.get("url")

        if not title or not url:
            excluded_invalid_article += 1
            continue

        locations = item.get("locations", [])

        if not isinstance(locations, list):
            locations = []

        valid_locations = filter_locations(locations)

        if not valid_locations:
            excluded_no_location += 1
            continue

        map_item = item.copy()
        map_item["locations"] = valid_locations

        # Keep primary_location only if it exists in the filtered locations.
        valid_names = {
            location["municipality"]
            for location in valid_locations
        }

        if map_item.get("primary_location") not in valid_names:
            map_item["primary_location"] = valid_locations[0]["municipality"]

        map_item["location_status"] = "identified"

        map_news.append(map_item)
        total_location_matches += len(valid_locations)

    statistics = {
        "total_processed": len(news_items),
        "included": len(map_news),
        "excluded_no_location": excluded_no_location,
        "excluded_invalid_article": excluded_invalid_article,
        "total_location_matches": total_location_matches,
    }

    return map_news, statistics


def save_map_news(news_items: list[dict]) -> None:
    """Save map-compatible news as JSON."""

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
        file.write("\n")


def main():
    print("=" * 50)
    print("SUOMI NEWS MAP - MAP FILTER")
    print("=" * 50)

    print("\n[1] Loading processed news...")

    news_items = load_processed_news()

    print(f"Loaded: {len(news_items)} news items")

    print("\n[2] Filtering map-compatible news...")

    map_news, statistics = filter_news(news_items)

    print("\nFilter statistics:")
    print(f"Processed news: {statistics['total_processed']}")
    print(f"Included in map: {statistics['included']}")
    print(f"Excluded without valid location: {statistics['excluded_no_location']}")
    print(f"Excluded invalid articles: {statistics['excluded_invalid_article']}")
    print(f"Valid location matches: {statistics['total_location_matches']}")

    print("\n[3] Saving map dataset...")

    save_map_news(map_news)

    print(f"Output: {OUTPUT_FILE}")

    print("\nMap filter finished successfully.")
    print("=" * 50)


if __name__ == "__main__":
    main()
