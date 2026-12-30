from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from app.routes import upload, papers, search, ask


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

app.include_router(
    search.router,
    tags=["Semantic Search"]
)

app.include_router(
    ask.router,
    tags=["AI Research Assistant"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to PaperLens",
        "status": "running"
    }

# PaperLens dashboard routes
from app.routes import library
app.include_router(library.router, tags=["Library"])
