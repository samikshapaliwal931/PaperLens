from fastapi import FastAPI
from app.routes import upload, papers


app = FastAPI(
    title="PaperLens",
    description="AI-powered Research Paper Intelligence Platform",
    version="1.0.0"
)


app.include_router(
    upload.router,
    tags=["PDF Upload"]
)

app.include_router(
    papers.router,
    tags=["Research Papers"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to PaperLens",
        "status": "running"
    }