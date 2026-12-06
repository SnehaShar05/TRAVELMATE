from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.rag.langchain_pipeline.pipeline import generate_answer

router = APIRouter()


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)


@router.post("/chat")
def chat(request: ChatRequest):
    try:
        result = generate_answer(request.query)

        return {
            "status": "success",
            "query": result["query"],
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except ValueError as error:
        print("TRAVELMATE VALIDATION ERROR:", repr(error))
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print("TRAVELMATE ERROR DETAILS:", str(error))
        raise HTTPException(
            status_code=503,
            detail=f"TravelMate error: {str(error)}"
        )