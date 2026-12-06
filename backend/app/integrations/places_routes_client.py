import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSRM_ROUTE_URL = "https://router.project-osrm.org/route/v1/driving"
REQUEST_TIMEOUT = 15
HEADERS = {"User-Agent": "TravelMate-App/1.0"}


def search_place(query: str, limit: int = 5) -> dict:
    """Search places/landmarks using OpenStreetMap Nominatim."""
    if not query or not query.strip():
        raise ValueError("Place query cannot be empty")

    resp = requests.get(
        NOMINATIM_URL,
        params={"q": query.strip(), "format": "json", "limit": limit},
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    items = resp.json()

    places = [
        {
            "name": item.get("display_name"),
            "lat": float(item["lat"]),
            "lon": float(item["lon"]),
            "type": item.get("type"),
        }
        for item in items
    ]
    return {"ok": True, "query": query, "places": places}


def get_route_summary(origin: str, destination: str) -> dict:
    """Estimate driving distance (km) and duration (minutes) between two places."""
    orig_res = search_place(origin, limit=1)
    dest_res = search_place(destination, limit=1)

    if not orig_res["places"] or not dest_res["places"]:
        return {"ok": False, "error": "Could not geocode origin or destination"}

    o = orig_res["places"][0]
    d = dest_res["places"][0]

    url = f"{OSRM_ROUTE_URL}/{o['lon']},{o['lat']};{d['lon']},{d['lat']}"
    resp = requests.get(
        url,
        params={"overview": "false"},
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()

    routes = data.get("routes") or []
    if not routes:
        return {"ok": False, "error": "No route found"}

    route = routes[0]
    return {
        "ok": True,
        "origin": o["name"],
        "destination": d["name"],
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_min": round(route["duration"] / 60, 1),
    }