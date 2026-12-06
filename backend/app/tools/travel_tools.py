import requests
from app.integrations.weather_client import get_city_weather
from app.integrations.currency_client import convert_currency
from app.integrations.places_routes_client import search_place, get_route_summary


def safe_weather_tool(city: str, days: int = 3) -> dict:
    try:
        return get_city_weather(city=city, days=days)
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "tool": "weather", "error": str(exc)}


def safe_currency_tool(amount: float, from_currency: str, to_currency: str) -> dict:
    try:
        return convert_currency(amount=amount, from_currency=from_currency, to_currency=to_currency)
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "tool": "currency", "error": str(exc)}


def safe_place_search_tool(query: str, limit: int = 5) -> dict:
    try:
        return search_place(query=query, limit=limit)
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "tool": "places", "error": str(exc)}


def safe_route_tool(origin: str, destination: str) -> dict:
    try:
        return get_route_summary(origin=origin, destination=destination)
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "tool": "route", "error": str(exc)}