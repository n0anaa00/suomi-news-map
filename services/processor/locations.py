
import json
import re
from pathlib import Path

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MUNICIPALITIES_FILE = PROJECT_ROOT / "data" / "municipalities.json"

# Tilastokeskuksen kuntien ja maakuntien vuoden 2026 luokitusavain.
STATISTICS_FINLAND_API = (
    "https://api.stat.fi/classificationservice/open/api/"
    "classifications/v2/correspondenceTables/"
    "kunta_1_20260101%23maakunta_1_20260101/"
    "maps?content=data&format=json&lang=fi&meta=min"
)

# Tunnettuja taivutusmuotoja ja paikannimien aliaksia.
# Alias viittaa aina viralliseen kunnan nimeen.
LOCATION_ALIASES = {
    "Helsingin": "Helsinki",
    "Helsingissä": "Helsinki",
    "Helsingistä": "Helsinki",
    "Helsinkiin": "Helsinki",

    "Espoon": "Espoo",
    "Espoossa": "Espoo",
    "Espoosta": "Espoo",
    "Espooseen": "Espoo",

    "Vantaan": "Vantaa",
    "Vantaalla": "Vantaa",
    "Vantaalta": "Vantaa",
    "Vantaalle": "Vantaa",

    "Tampereen": "Tampere",
    "Tampereella": "Tampere",
    "Tampereelta": "Tampere",
    "Tampereelle": "Tampere",
    "Pispalassa": "Tampere",
    "Pispalasta": "Tampere",
    "Pispalaan": "Tampere",

    "Turun": "Turku",
    "Turussa": "Turku",
    "Turusta": "Turku",
    "Turkuun": "Turku",

    "Oulun": "Oulu",
    "Oulussa": "Oulu",
    "Oulusta": "Oulu",
    "Ouluun": "Oulu",

    "Jyväskylän": "Jyväskylä",
    "Jyväskylässä": "Jyväskylä",
    "Jyväskylästä": "Jyväskylä",
    "Jyväskylään": "Jyväskylä",

    "Kuopion": "Kuopio",
    "Kuopiossa": "Kuopio",
    "Kuopiosta": "Kuopio",
    "Kuopioon": "Kuopio",

    "Lahden": "Lahti",
    "Lahdessa": "Lahti",
    "Lahdesta": "Lahti",
    "Lahteen": "Lahti",

    "Rovaniemen": "Rovaniemi",
    "Rovaniemellä": "Rovaniemi",
    "Rovaniemeltä": "Rovaniemi",
    "Rovaniemelle": "Rovaniemi",

    "Porin": "Pori",
    "Porissa": "Pori",
    "Porista": "Pori",
    "Poriin": "Pori",

    "Lappeenrannan": "Lappeenranta",
    "Lappeenrannassa": "Lappeenranta",
    "Lappeenrannasta": "Lappeenranta",
    "Lappeenrantaan": "Lappeenranta",

    "Seinäjoen": "Seinäjoki",
    "Seinäjoella": "Seinäjoki",
    "Seinäjoelta": "Seinäjoki",
    "Seinäjoelle": "Seinäjoki",

    "Vaasan": "Vaasa",
    "Vaasassa": "Vaasa",
    "Vaasasta": "Vaasa",
    "Vaasaan": "Vaasa",

    "Joensuun": "Joensuu",
    "Joensuussa": "Joensuu",
    "Joensuusta": "Joensuu",
    "Joensuuhun": "Joensuu",

    "Mikkelin": "Mikkeli",
    "Mikkelissä": "Mikkeli",
    "Mikkelistä": "Mikkeli",
    "Mikkeliin": "Mikkeli",

    "Kouvolan": "Kouvola",
    "Kouvolassa": "Kouvola",
    "Kouvolasta": "Kouvola",
    "Kouvolaan": "Kouvola",

    "Kotkan": "Kotka",
    "Kotkassa": "Kotka",
    "Kotkasta": "Kotka",
    "Kotkaan": "Kotka",

    "Kokkolan": "Kokkola",
    "Kokkolassa": "Kokkola",
    "Kokkolasta": "Kokkola",
    "Kokkolaan": "Kokkola",

    "Hämeenlinnan": "Hämeenlinna",
    "Hämeenlinnassa": "Hämeenlinna",
    "Hämeenlinnasta": "Hämeenlinna",
    "Hämeenlinnaan": "Hämeenlinna",
}


def download_municipalities() -> list[dict]:
    """Download official municipality and region data from Statistics Finland."""

    print("Downloading 2026 municipality data from Statistics Finland...")

    response = requests.get(
        STATISTICS_FINLAND_API,
        headers={"User-Agent": "SuomiNewsMap/0.1"},
        timeout=30
    )
    response.raise_for_status()

    source_data = response.json()
    municipalities = []

    for item in source_data:
        municipality_name = next(
            (
                name["name"]
                for name in item["sourceItem"]["classificationItemNames"]
                if name["lang"] == "fi"
            ),
            None
        )

        region_name = next(
            (
                name["name"]
                for name in item["targetItem"]["classificationItemNames"]
                if name["lang"] == "fi"
            ),
            None
        )

        if not municipality_name or not region_name:
            continue

        municipality_code = item["sourceItem"]["code"]
        region_code = item["targetItem"]["code"]

        municipalities.append({
            "code": municipality_code,
            "name": municipality_name,
            "region_code": region_code,
            "region": region_name,
            "latitude": None,
            "longitude": None
        })

    if len(municipalities) != 308:
        raise ValueError(
            f"Expected 308 municipalities, received {len(municipalities)}. "
            "Municipality data was not saved."
        )

    MUNICIPALITIES_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with MUNICIPALITIES_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            municipalities,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"Saved {len(municipalities)} municipalities.")

    return municipalities


def load_municipalities() -> list[dict]:
    """Load cached municipalities or download them if missing."""

    if not MUNICIPALITIES_FILE.exists():
        return download_municipalities()

    with MUNICIPALITIES_FILE.open("r", encoding="utf-8") as file:
        municipalities = json.load(file)

    if len(municipalities) != 308:
        print("Municipality data is incomplete. Downloading again.")
        return download_municipalities()

    return municipalities


MUNICIPALITIES = load_municipalities()

MUNICIPALITY_LOOKUP = {
    municipality["name"].casefold(): municipality
    for municipality in MUNICIPALITIES
}


def find_locations(text: str | None) -> list[dict]:
    """Find all known municipalities and aliases in text."""

    if not text:
        return []

    matches = {}

    searchable_names = {
        municipality["name"]: municipality["name"]
        for municipality in MUNICIPALITIES
    }

    searchable_names.update(LOCATION_ALIASES)

    # Longer names first to reduce partial-name matches.
    sorted_names = sorted(
        searchable_names.items(),
        key=lambda item: len(item[0]),
        reverse=True
    )

    for searchable_name, municipality_name in sorted_names:
        pattern = rf"(?<!\w){re.escape(searchable_name)}(?!\w)"

        for match in re.finditer(
            pattern,
            text,
            flags=re.IGNORECASE
        ):
            municipality = MUNICIPALITY_LOOKUP.get(
                municipality_name.casefold()
            )

            if municipality is None:
                continue

            matches[municipality_name] = {
                "municipality": municipality["name"],
                "municipality_code": municipality["code"],
                "region": municipality["region"],
                "region_code": municipality["region_code"],
                "matched_text": match.group(0),
                "location_level": "municipality",
                "latitude": municipality["latitude"],
                "longitude": municipality["longitude"]
            }

    return list(matches.values())
