from unittest.mock import patch, MagicMock
import requests
from app.tools.travel_tools import (
    safe_weather_tool,
    safe_currency_tool,
    safe_route_tool,
)


def test_weather_tool_success():
    geo_mock = MagicMock()
    geo_mock.json.return_value = {
        "results": [{"name": "Delhi", "country": "India", "latitude": 28.61, "longitude": 77.20}]
    }
    forecast_mock = MagicMock()
    forecast_mock.json.return_value = {
        "current": {"temperature_2m": 28.5},
        "daily": {"temperature_2m_max": [31.0]},
    }

    with patch("app.integrations.weather_client.requests.get", side_effect=[geo_mock, forecast_mock]):
        res = safe_weather_tool("Delhi")

    assert res["ok"] is True
    assert res["city"] == "Delhi"
    assert res["current"]["temperature_2m"] == 28.5


def test_weather_tool_handles_network_failure():
    with patch(
        "app.integrations.weather_client.requests.get",
        side_effect=requests.exceptions.Timeout("Timed out"),
    ):
        res = safe_weather_tool("Delhi")

    assert res["ok"] is False
    assert res["tool"] == "weather"
    assert "Timed out" in res["error"]


def test_currency_tool_same_currency():
    res = safe_currency_tool(100, "INR", "inr")
    assert res["ok"] is True
    assert res["converted_amount"] == 100
    assert res["rate"] == 1.0


def test_currency_tool_handles_http_error():
    err_resp = MagicMock()
    err_resp.raise_for_status.side_effect = requests.exceptions.HTTPError("503 Server Error")

    with patch("app.integrations.currency_client.requests.get", return_value=err_resp):
        res = safe_currency_tool(50, "USD", "INR")

    assert res["ok"] is False
    assert res["tool"] == "currency"


def test_route_tool_missing_place():
    empty_geo = MagicMock()
    empty_geo.json.return_value = []

    with patch("app.integrations.places_routes_client.requests.get", return_value=empty_geo):
        res = safe_route_tool("NowherePlace123", "Delhi")

    assert res["ok"] is False