
import logging

from fastapi import APIRouter, HTTPException

from app.rag.hybrid_search import search_hybrid
from app.rag.context_builder import build_context
from app.rag.answer_generator import generate_answer

from app.schemas.query import QueryRequest, QueryResponse


logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
def process_query(request: QueryRequest):

    try:
        query = request.query.strip()

        # STEP 1: Hybrid retrieval
        retrieved_chunks = search_hybrid(
            query=query,
            top_k=5,
            candidate_k=10
        )

        # STEP 2: Build context
        context_data = build_context(
            retrieved_chunks,
            max_chunks=5
        )

        # STEP 3: Generate LLM answer
        result = generate_answer(
            query=query,
            context_data=context_data
        )

        return result

    except Exception:
        logger.exception("TravelMate query processing failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to process your travel query."
        )
