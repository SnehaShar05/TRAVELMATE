from unittest.mock import patch

from app.agents.tool_router import run_live_tools
from app.rag.hybrid_search import detect_cities, filter_results_by_city
from app.rag.reranker import detect_query_intent, rerank_results
from app.rag.answer_generator import build_travel_prompt


def test_city_detection_known_and_unknown():
    assert detect_cities("Best monuments in Delhi") == ["Delhi"]
    assert detect_cities("Compare Delhi and Jaipur") == ["Jaipur", "Delhi"] or set(
        detect_cities("Compare Delhi and Jaipur")
    ) == {"Delhi", "Jaipur"}
    assert detect_cities("Best beaches in Goa") == []


def test_intent_detection():
    assert detect_query_intent("What is the weather in Jaipur?") == "weather_search"
    assert detect_query_intent("Is Delhi safe for solo travellers?") == "safety_search"
    assert detect_query_intent("Tell me something random") == "general_search"


def test_rerank_empty_results():
    assert rerank_results("places in Delhi", []) == []


def test_city_filter_removes_mismatched_city():
    sample = [
        {"chunk_id": "1", "city": "Delhi", "text": "Red Fort"},
        {"chunk_id": "2", "city": "Jaipur", "text": "Hawa Mahal"},
    ]
    filtered = filter_results_by_city(sample, ["Delhi"])
    assert len(filtered) == 1
    assert filtered[0]["city"] == "Delhi"


def test_weather_follow_up_uses_previous_user_city():
    history = [
        {"role": "user", "content": "Help me plan a Jaipur trip"},
        {"role": "assistant", "content": "Here is an itinerary for Jaipur."},
    ]

    with patch(
        "app.agents.tool_router.safe_weather_tool",
        return_value={"ok": True, "city": "Jaipur"},
    ) as weather_tool:
        live_data = run_live_tools(
            "What is the weather these days there?",
            conversation_history=history,
        )

    weather_tool.assert_called_once_with("Jaipur")
    assert live_data["weather"]["city"] == "Jaipur"


def test_weather_follow_up_prefers_explicit_city():
    history = [{"role": "user", "content": "Help me plan a Jaipur trip"}]

    with patch(
        "app.agents.tool_router.safe_weather_tool",
        return_value={"ok": True, "city": "Delhi"},
    ) as weather_tool:
        run_live_tools(
            "What is the weather in Delhi?",
            conversation_history=history,
        )

    weather_tool.assert_called_once_with("Delhi")


def test_travel_prompt_includes_conversation_history():
    prompt = build_travel_prompt(
        query="What is the weather there?",
        context="Jaipur is in Rajasthan.",
        conversation_history=[
            {"role": "user", "content": "I am planning a trip to Jaipur."}
        ],
    )

    assert "User: I am planning a trip to Jaipur." in prompt
    assert 'resolve references such as "there" or "it"' in prompt