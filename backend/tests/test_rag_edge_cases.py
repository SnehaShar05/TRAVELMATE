from app.rag.hybrid_search import detect_cities, filter_results_by_city
from app.rag.reranker import detect_query_intent, rerank_results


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