import os
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)

GEOCODE_URL = "https://geocode.googleapis.com/v4/geocode/address"
CURRENT_WEATHER_URL = "https://weather.googleapis.com/v1/currentConditions:lookup"
DAILY_FORECAST_URL = "https://weather.googleapis.com/v1/forecast/days:lookup"
REQUEST_TIMEOUT = 15


def _quantity(period: dict) -> float:
    precipitation = period.get("precipitation") or {}
    qpf = precipitation.get("qpf") or {}
    return qpf.get("quantity", 0)


def get_city_weather(city: str, days: int = 3) -> dict:
    """Fetch current weather and a short-term forecast via Google Maps Platform."""
    if not city or not city.strip():
        raise ValueError("City name cannot be empty")

    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GOOGLE_MAPS_API_KEY is missing from .env")

    days = max(1, min(days, 7))
    geocode_resp = requests.get(
        GEOCODE_URL,
        params={"address.addressLines": city.strip(), "key": api_key},
        timeout=REQUEST_TIMEOUT,
    )
    geocode_resp.raise_for_status()
    places = geocode_resp.json().get("results") or []
    if not places:
        return {"ok": False, "error": f"City not found: {city}"}

    place = places[0]
    location = place["location"]
    latitude = location["latitude"]
    longitude = location["longitude"]
    location_params = {
        "key": api_key,
        "location.latitude": latitude,
        "location.longitude": longitude,
    }

    current_resp = requests.get(
        CURRENT_WEATHER_URL,
        params=location_params,
        timeout=REQUEST_TIMEOUT,
    )
    current_resp.raise_for_status()
    current = current_resp.json()

    forecast_resp = requests.get(
        DAILY_FORECAST_URL,
        params={**location_params, "days": days},
        timeout=REQUEST_TIMEOUT,
    )
    forecast_resp.raise_for_status()
    forecast_days = (forecast_resp.json().get("forecastDays") or [])[:days]

    address_components = place.get("addressComponents") or []

    def component_text(component_type: str) -> str | None:
        for component in address_components:
            if component_type in component.get("types", []):
                return component.get("longText") or component.get("shortText")
        return None

    temperature = current.get("temperature") or {}
    wind = current.get("wind") or {}
    wind_speed = wind.get("speed") or {}
    weather_condition = current.get("weatherCondition") or {}
    description = weather_condition.get("description") or {}

    return {
        "ok": True,
        "city": component_text("locality") or city.strip(),
        "country": component_text("country"),
        "current": {
            "temperature_2m": temperature.get("degrees"),
            "relative_humidity_2m": current.get("relativeHumidity"),
            "wind_speed_10m": wind_speed.get("value"),
            "weather_code": weather_condition.get("type"),
            "weather_description": description.get("text"),
        },
        "daily": {
            "temperature_2m_max": [
                (day.get("maxTemperature") or {}).get("degrees")
                for day in forecast_days
            ],
            "temperature_2m_min": [
                (day.get("minTemperature") or {}).get("degrees")
                for day in forecast_days
            ],
            "precipitation_sum": [
                _quantity(day.get("daytimeForecast") or {})
                + _quantity(day.get("nighttimeForecast") or {})
                for day in forecast_days
            ],
        },
    }
