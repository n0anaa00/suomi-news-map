
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MAP_NEWS_FILE = PROJECT_ROOT / "data" / "processed" / "map_news.json"

app = FastAPI(
    title="Suomi News Map API",
    description="API for Finnish news with geographic locations.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_map_news() -> list[dict]:
    """Load the latest map-compatible news."""

    if not MAP_NEWS_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="Map news dataset is not available.",
        )

    try:
        with MAP_NEWS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        raise HTTPException(
            status_code=500,
            detail="Unable to read map news dataset.",
        )

    if not isinstance(data, list):
        raise HTTPException(
            status_code=500,
            detail="Map news dataset has an invalid format.",
        )

    return data


@app.get("/")
def root():
    return {
        "name": "Suomi News Map API",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "dataset_available": MAP_NEWS_FILE.exists(),
    }


@app.get("/api/news")
def get_news(
    municipality: str | None = Query(default=None),
    region: str | None = Query(default=None),
):
    """Return map-compatible news, optionally filtered by location."""

    news = load_map_news()

    if municipality:
        news = [
            item for item in news
            if any(
                location.get("municipality", "").casefold()
                == municipality.casefold()
                for location in item.get("locations", [])
            )
        ]

    if region:
        news = [
            item for item in news
            if any(
                location.get("region", "").casefold()
                == region.casefold()
                for location in item.get("locations", [])
            )
        ]

    return {
        "count": len(news),
        "items": news,
    }


@app.get("/api/news/{news_id}")
def get_news_item(news_id: str):
    """Return one news item by its ID."""

    news = load_map_news()

    for item in news:
        if item.get("id") == news_id:
            return item

    raise HTTPException(
        status_code=404,
        detail="News item not found.",
    )


@app.get("/api/locations")
def get_locations():
    """Return unique municipalities represented in map news."""

    news = load_map_news()
    locations = {}

    for item in news:
        for location in item.get("locations", []):
            code = location.get("municipality_code")

            if code and code not in locations:
                locations[code] = location

    return {
        "count": len(locations),
        "items": list(locations.values()),
    }
