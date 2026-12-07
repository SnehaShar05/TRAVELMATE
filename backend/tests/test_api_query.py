from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_query_validation_rejects_short_input():
    resp = client.post("/api/query", json={"query": "hi"})
    assert resp.status_code == 422


def test_query_returns_rag_and_live_data():
    fake_chunks = [
        {
            "chunk_id": "Travel Directory Jaipur_chunk_0",
            "document_id": "Travel Directory Jaipur",
            "file_name": "Travel Directory Jaipur.docx",
            "source": "Travel Directory Jaipur.docx",
            "city": "Jaipur",
            "document_type": "travel_directory",
            "text": "Hawa Mahal is a famous monument in Jaipur.",
        }
    ]
    fake_live = {"weather": {"ok": True, "city": "Jaipur", "current": {"temperature_2m": 30.0}}}

    with (
        patch("app.api.query.search_hybrid", return_value=fake_chunks),
        patch("app.api.query.run_live_tools", return_value=fake_live),
        patch("app.rag.answer_generator.generate_completion", return_value="Visit Hawa Mahal [TM-S1]. It is 30°C."),
    ):
        resp = client.post("/api/query", json={"query": "Places and weather in Jaipur"})

    assert resp.status_code == 200
    body = resp.json()
    assert "Hawa Mahal" in body["answer"]
    assert body["source_ids"] == ["TM-S1"]
    assert body["live_data"]["weather"]["ok"] is True


def test_query_accepts_history_for_follow_up_questions():
    history = [
        {"role": "user", "content": "Help me plan a Jaipur trip"},
        {"role": "assistant", "content": "Here is an itinerary for Jaipur."},
    ]
    result = {
        "answer": "The weather in Jaipur is ...",
        "sources": [],
        "source_ids": [],
        "live_data": {"weather": {"ok": True, "city": "Jaipur"}},
    }

    with (
        patch("app.api.query.search_hybrid", return_value=[]),
        patch("app.api.query.build_context", return_value={"context": "", "sources": []}),
        patch("app.api.query.run_live_tools", return_value=result["live_data"]) as live_tools,
        patch("app.api.query.generate_answer", return_value=result) as answer_generator,
    ):
        response = client.post(
            "/api/query",
            json={
                "query": "What is the weather these days there?",
                "history": history,
            },
        )

    assert response.status_code == 200
    live_tools.assert_called_once_with(
        "What is the weather these days there?",
        conversation_history=history,
    )
    assert answer_generator.call_args.kwargs["conversation_history"] == history


def test_query_handles_llm_failure_cleanly():
    with (
        patch("app.api.query.search_hybrid", return_value=[]),
        patch("app.api.query.run_live_tools", side_effect=RuntimeError("Unexpected error")),
    ):
        resp = client.post("/api/query", json={"query": "Best places in Delhi"})

    assert resp.status_code == 500
    assert resp.json()["detail"] == "Unable to process your travel query."