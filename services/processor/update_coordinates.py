
import json
import os
import tempfile
from pathlib import Path

import requests
from pyproj import Transformer
from shapely.geometry import shape


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MUNICIPALITIES_FILE = PROJECT_ROOT / "data" / "municipalities.json"

WFS_URL = "https://geo.stat.fi/geoserver/wfs"

WFS_PARAMS = {
    "service": "WFS",
    "version": "2.0.0",
    "request": "GetFeature",
    "typeNames": "tilastointialueet:kunta4500k_2026",
    "outputFormat": "application/json",
    "srsName": "EPSG:3067",
}


def normalize_code(code):
    """Normalize municipality codes to three digits."""
    return str(code).strip().zfill(3)


def load_municipalities():
    if not MUNICIPALITIES_FILE.exists():
        raise FileNotFoundError(
            f"Municipality file not found: {MUNICIPALITIES_FILE}"
        )

    with MUNICIPALITIES_FILE.open("r", encoding="utf-8") as file:
        municipalities = json.load(file)

    if len(municipalities) != 308:
        raise ValueError(
            f"Expected 308 municipalities, found {len(municipalities)}."
        )

    return municipalities


def download_municipality_geodata():
    print("[1] Downloading municipality boundaries from Statistics Finland...")

    response = requests.get(
        WFS_URL,
        params=WFS_PARAMS,
        timeout=60,
    )
    response.raise_for_status()

    data = response.json()

    if "features" not in data:
        raise ValueError("The WFS response does not contain GeoJSON features.")

    features = data["features"]

    print(f"Downloaded features: {len(features)}")

    return features


def calculate_coordinates(features):
    print("[2] Calculating municipality coordinates...")

    # Convert ETRS-TM35FIN coordinates to WGS84.
    transformer = Transformer.from_crs(
        "EPSG:3067",
        "EPSG:4326",
        always_xy=True,
    )

    coordinates = {}

    for feature in features:
        properties = feature.get("properties", {})
        code = properties.get("kunta")
        geometry_data = feature.get("geometry")

        if code is None or geometry_data is None:
            continue

        code = normalize_code(code)

        geometry = shape(geometry_data)

        if geometry.is_empty:
            continue

        # A representative point is guaranteed to be inside the geometry.
        point = geometry.representative_point()

        longitude, latitude = transformer.transform(
            point.x,
            point.y,
        )

        # Basic validation for Finnish municipality coordinates.
        if not (59 <= latitude <= 71 and 19 <= longitude <= 32):
            print(f"Warning: unusual coordinates for municipality {code}")
            continue

        coordinates[code] = {
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6),
        }

    print(f"Coordinates calculated: {len(coordinates)}")

    return coordinates


def update_municipality_data(municipalities, coordinates):
    print("[3] Matching coordinates with municipality database...")

    missing_codes = []

    for municipality in municipalities:
        code = normalize_code(municipality["code"])

        if code not in coordinates:
            missing_codes.append(code)
            continue

        municipality["latitude"] = coordinates[code]["latitude"]
        municipality["longitude"] = coordinates[code]["longitude"]

    if missing_codes:
        raise ValueError(
            "Coordinates missing for municipality codes: "
            + ", ".join(missing_codes)
        )

    return municipalities


def save_municipalities(municipalities):
    print("[4] Saving updated municipality database...")

    # Write to a temporary file first to avoid corrupting the original.
    fd, temporary_path = tempfile.mkstemp(
        dir=MUNICIPALITIES_FILE.parent,
        suffix=".tmp",
        text=True,
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(
                municipalities,
                file,
                ensure_ascii=False,
                indent=2,
            )
            file.write("\n")

        os.replace(temporary_path, MUNICIPALITIES_FILE)

    except Exception:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        raise

    print(f"Updated file: {MUNICIPALITIES_FILE}")


def main():
    print("=" * 50)
    print("SUOMI NEWS MAP - MUNICIPALITY COORDINATES")
    print("=" * 50)

    municipalities = load_municipalities()
    print(f"Municipalities loaded: {len(municipalities)}")

    features = download_municipality_geodata()
    coordinates = calculate_coordinates(features)

    updated = update_municipality_data(
        municipalities,
        coordinates,
    )

    save_municipalities(updated)

    print()
    print("Coordinate update completed successfully.")
    print(f"Municipalities updated: {len(updated)}")
    print("=" * 50)


if __name__ == "__main__":
    main()
