import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT = 15


def get_city_weather(city: str, days: int = 3) -> dict:
    """Fetch current weather and short-term forecast for a city via Open-Meteo."""
    if not city or not city.strip():
        raise ValueError("City name cannot be empty")

    days = max(1, min(days, 7))

    geo_resp = requests.get(
        GEOCODE_URL,
        params={"name": city.strip(), "count": 1, "language": "en", "format": "json"},
        timeout=REQUEST_TIMEOUT,
    )
    geo_resp.raise_for_status()
    results = geo_resp.json().get("results") or []

    if not results:
        return {"ok": False, "error": f"City not found: {city}"}

    place = results[0]
    lat, lon = place["latitude"], place["longitude"]

    weather_resp = requests.get(
        FORECAST_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "forecast_days": days,
            "timezone": "auto",
        },
        timeout=REQUEST_TIMEOUT,
    )
    weather_resp.raise_for_status()
    data = weather_resp.json()

    return {
        "ok": True,
        "city": place.get("name", city),
        "country": place.get("country"),
        "current": data.get("current", {}),
        "daily": data.get("daily", {}),
    }