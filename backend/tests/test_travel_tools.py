from unittest.mock import patch, MagicMock
import requests
from app.tools.travel_tools import (
    safe_weather_tool,
    safe_currency_tool,
    safe_place_search_tool,
    safe_route_tool,
)


def test_weather_tool_success():
    geo_mock = MagicMock()
    geo_mock.json.return_value = {
        "results": [
            {
                "location": {"latitude": 28.61, "longitude": 77.20},
                "addressComponents": [
                    {"types": ["locality"], "longText": "Delhi"},
                    {"types": ["country"], "longText": "India"},
                ],
            }
        ]
    }
    current_mock = MagicMock()
    current_mock.json.return_value = {
        "temperature": {"degrees": 28.5},
        "relativeHumidity": 60,
        "wind": {"speed": {"value": 12.0}},
        "weatherCondition": {
            "type": "SUNNY",
            "description": {"text": "Sunny"},
        },
    }
    forecast_mock = MagicMock()
    forecast_mock.json.return_value = {
        "forecastDays": [
            {
                "maxTemperature": {"degrees": 31.0},
                "minTemperature": {"degrees": 23.0},
                "daytimeForecast": {
                    "precipitation": {"qpf": {"quantity": 1.0}}
                },
                "nighttimeForecast": {
                    "precipitation": {"qpf": {"quantity": 0.5}}
                },
            }
        ]
    }

    with (
        patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": "test-key"}),
        patch(
            "app.integrations.weather_client.requests.get",
            side_effect=[geo_mock, current_mock, forecast_mock],
        ) as get_mock,
    ):
        res = safe_weather_tool("Delhi")

    assert res["ok"] is True
    assert res["city"] == "Delhi"
    assert res["country"] == "India"
    assert res["current"]["temperature_2m"] == 28.5
    assert res["current"]["weather_description"] == "Sunny"
    assert res["daily"]["precipitation_sum"] == [1.5]
    assert get_mock.call_count == 3
    assert get_mock.call_args_list[0].kwargs["params"]["key"] == "test-key"


def test_weather_tool_requires_google_maps_key():
    with patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": ""}):
        res = safe_weather_tool("Delhi")

    assert res["ok"] is False
    assert "GOOGLE_MAPS_API_KEY" in res["error"]


def test_weather_tool_handles_network_failure():
    with (
        patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": "test-key"}),
        patch(
            "app.integrations.weather_client.requests.get",
            side_effect=requests.exceptions.Timeout("Timed out"),
        ),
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


def test_place_search_uses_google_places_api():
    places_mock = MagicMock()
    places_mock.json.return_value = {
        "places": [
            {
                "displayName": {"text": "Red Fort"},
                "formattedAddress": "Netaji Subhash Marg, Delhi, India",
                "location": {"latitude": 28.6562, "longitude": 77.2410},
                "primaryType": "historical_landmark",
            }
        ]
    }

    with (
        patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": "test-key"}),
        patch(
            "app.integrations.places_routes_client.requests.post",
            return_value=places_mock,
        ) as post_mock,
    ):
        result = safe_place_search_tool("Red Fort", limit=3)

    assert result["ok"] is True
    assert result["places"][0]["name"] == "Red Fort"
    assert result["places"][0]["lat"] == 28.6562
    assert result["places"][0]["type"] == "historical_landmark"
    assert post_mock.call_args.kwargs["headers"]["X-Goog-Api-Key"] == "test-key"
    assert post_mock.call_args.kwargs["json"]["pageSize"] == 3


def test_route_tool_uses_google_routes_api():
    routes_mock = MagicMock()
    routes_mock.json.return_value = {
        "routes": [{"distanceMeters": 139000, "duration": "7200s"}]
    }

    with (
        patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": "test-key"}),
        patch(
            "app.integrations.places_routes_client.requests.post",
            return_value=routes_mock,
        ) as post_mock,
    ):
        result = safe_route_tool("Delhi", "Jaipur")

    assert result["ok"] is True
    assert result["distance_km"] == 139
    assert result["duration_min"] == 120
    assert post_mock.call_args.kwargs["headers"]["X-Goog-Api-Key"] == "test-key"
    assert post_mock.call_args.kwargs["json"]["origin"] == {"address": "Delhi"}


def test_route_tool_handles_no_route():
    empty_route = MagicMock()
    empty_route.json.return_value = {"routes": []}

    with (
        patch.dict("os.environ", {"GOOGLE_MAPS_API_KEY": "test-key"}),
        patch(
            "app.integrations.places_routes_client.requests.post",
            return_value=empty_route,
        ),
    ):
        res = safe_route_tool("NowherePlace123", "Delhi")

    assert res["ok"] is False