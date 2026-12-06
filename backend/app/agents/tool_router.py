import re
from app.tools.travel_tools import (
    safe_weather_tool,
    safe_currency_tool,
    safe_route_tool,
)

KNOWN_CITIES = ["Delhi", "Jaipur"]  # Extend as more cities are added


def _extract_city(query: str) -> str | None:
    for city in KNOWN_CITIES:
        if re.search(rf"\b{re.escape(city)}\b", query, re.IGNORECASE):
            return city
    # Fallback: match "weather in <City>"
    match = re.search(r"\b(?:in|for|at)\s+([A-Z][a-zA-Z\s]{1,30})", query)
    return match.group(1).strip() if match else None


def run_live_tools(query: str) -> dict:
    """
    Detect if a query needs live external data (weather, currency, route)
    and execute the corresponding tool(s) from travel_tools.py.
    """
    live_data = {}
    q_lower = query.lower()

    # 1. Weather detection
    if any(word in q_lower for word in ["weather", "temperature", "forecast", "climate", "rain"]):
        city = _extract_city(query)
        if city:
            live_data["weather"] = safe_weather_tool(city)

    # 2. Currency conversion detection (e.g., "convert 100 USD to INR" or "50 EUR in INR")
    currency_match = re.search(
        r"(\d+(?:\.\d+)?)\s*([a-zA-Z]{3})\s+(?:to|in|into)\s+([a-zA-Z]{3})",
        query,
        re.IGNORECASE,
    )
    if currency_match:
        amount = float(currency_match.group(1))
        src = currency_match.group(2).upper()
        dst = currency_match.group(3).upper()
        live_data["currency"] = safe_currency_tool(amount, src, dst)

    # 3. Route / distance detection (e.g., "route from Delhi to Jaipur")
    route_match = re.search(
        r"\b(?:route|distance|drive|travel)\s+(?:from|between)\s+(.+?)\s+(?:to|and)\s+(.+?)(?:[?.!]|$)",
        query,
        re.IGNORECASE,
    )
    if route_match:
        origin = route_match.group(1).strip()
        destination = route_match.group(2).strip()
        live_data["route"] = safe_route_tool(origin, destination)

    return live_data


def format_live_data_for_llm(live_data: dict) -> str:
    """Format live tool outputs into a clean text block for the LLM prompt."""
    if not live_data:
        return ""

    sections = ["=== LIVE TOOL DATA ==="]
    for tool_name, result in live_data.items():
        if result.get("ok"):
            sections.append(f"[{tool_name.upper()}]: {result}")
        else:
            sections.append(f"[{tool_name.upper()} UNAVAILABLE]: {result.get('error')}")
    return "\n".join(sections)