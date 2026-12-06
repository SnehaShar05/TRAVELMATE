from fastapi import FastAPI

from app.api.chat import router as chat_router


app = FastAPI(
    title="TravelMate API",
    description="AI-powered Intelligent Travel Planning Assistant",
    version="1.0.0"
)


# Register Chat API
app.include_router(
    chat_router,
    prefix="/api",
    tags=["Chat"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to TravelMate!",
        "status": "Application is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "TravelMate"
    }