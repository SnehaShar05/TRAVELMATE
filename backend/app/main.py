from fastapi import FastAPI
 
app = FastAPI(
    title="TravelMate API",
    description="AI-powered Intelligent Travel Planning Assistant",
    version="1.0.0"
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