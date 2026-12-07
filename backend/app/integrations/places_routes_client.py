import os
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)

PLACES_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
COMPUTE_ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
REQUEST_TIMEOUT = 15
PLACES_FIELD_MASK = (
    "places.displayName,places.formattedAddress,places.location,places.primaryType"
)


def _get_api_key() -> str:
    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GOOGLE_MAPS_API_KEY is missing from .env")
    return api_key


def search_place(query: str, limit: int = 5) -> dict:
    """Search places and landmarks using Google Places API (New)."""
    if not query or not query.strip():
        raise ValueError("Place query cannot be empty")

    response = requests.post(
        PLACES_SEARCH_URL,
        json={"textQuery": query.strip(), "pageSize": max(1, min(limit, 20))},
        headers={
            "X-Goog-Api-Key": _get_api_key(),
            "X-Goog-FieldMask": PLACES_FIELD_MASK,
        },
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    items = response.json().get("places") or []

    places = []
    for item in items:
        location = item["location"]
        places.append(
            {
                "name": (item.get("displayName") or {}).get("text")
                or item.get("formattedAddress"),
                "lat": float(location["latitude"]),
                "lon": float(location["longitude"]),
                "type": item.get("primaryType"),
            }
        )

    return {"ok": True, "query": query, "places": places}


def get_route_summary(origin: str, destination: str) -> dict:
    """Get driving distance (km) and duration (minutes) via Google Routes API."""
    if not origin or not origin.strip():
        raise ValueError("Route origin cannot be empty")
    if not destination or not destination.strip():
        raise ValueError("Route destination cannot be empty")

    response = requests.post(
        COMPUTE_ROUTES_URL,
        json={
            "origin": {"address": origin.strip()},
            "destination": {"address": destination.strip()},
            "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_UNAWARE",
            "computeAlternativeRoutes": False,
            "units": "METRIC",
        },
        headers={
            "X-Goog-Api-Key": _get_api_key(),
            "X-Goog-FieldMask": "routes.distanceMeters,routes.duration",
        },
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    routes = response.json().get("routes") or []
    if not routes:
        return {"ok": False, "error": "No route found"}

    route = routes[0]
    duration_seconds = float(route["duration"].rstrip("s"))
    return {
        "ok": True,
        "origin": origin.strip(),
        "destination": destination.strip(),
        "distance_km": round(route["distanceMeters"] / 1000, 2),
        "duration_min": round(duration_seconds / 60, 1),
    }
