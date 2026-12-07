import logging

from fastapi import APIRouter, HTTPException

from app.rag.hybrid_search import search_hybrid
from app.rag.context_builder import build_context
from app.rag.answer_generator import generate_answer
from app.agents.tool_router import run_live_tools, format_live_data_for_llm
from app.schemas.query import QueryRequest, QueryResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/query", response_model=QueryResponse)
def process_query(request: QueryRequest):
    try:
        query = request.query.strip()
        conversation_history = [
            turn.model_dump() for turn in request.history
        ]

        # STEP 1: Hybrid retrieval
        retrieved_chunks = search_hybrid(
            query=query,
            top_k=5,
            candidate_k=10,
        )

        # STEP 2: Build context
        context_data = build_context(
            retrieved_chunks,
            max_chunks=3,
        )

        # STEP 3: Run live travel tools (Task 7)
        live_data = run_live_tools(
            query,
            conversation_history=conversation_history,
        )
        live_context = format_live_data_for_llm(live_data)

        # STEP 4: Generate LLM answer
        result = generate_answer(
            query=query,
            context_data=context_data,
            live_context=live_context,
            live_data=live_data,
            conversation_history=conversation_history,
        )

        return result

    except Exception:
        logger.exception("TravelMate query processing failed.")
        raise HTTPException(
            status_code=500,
            detail="Unable to process your travel query.",
        )