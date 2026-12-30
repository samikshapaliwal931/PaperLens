from fastapi import FastAPI

app = FastAPI(
    title="PaperLens",
    description="AI-powered Research Paper Intelligence Platform",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to PaperLens",
        "status": "running"
    }