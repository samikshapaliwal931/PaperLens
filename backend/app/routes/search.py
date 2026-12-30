from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from uuid import UUID

from app.services.pdf_service import extract_text
from app.services.text_service import clean_text, fix_hyphens
from app.services.chunking_service import chunk_pages
from app.services.vector_service import store_chunks, search_chunks


router = APIRouter()


class SearchRequest(BaseModel):

    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


@router.post("/papers/{paper_id}/index")
def index_paper(paper_id: UUID):

    try:
        pages = extract_text(str(paper_id))

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Research paper not found"
        )

    processed_pages = [
        {
            "page_number": p["page_number"],
            "text": fix_hyphens(
                clean_text(p["text"], p["page_number"])
            )
        }
        for p in pages
    ]

    chunks = chunk_pages(processed_pages)

    if not chunks:
        raise HTTPException(
            status_code=422,
            detail="No extractable text found"
        )

    count = store_chunks(str(paper_id), chunks)

    return {
        "paper_id": str(paper_id),
        "total_chunks": count,
        "embedding_dimensions": 384,
        "message": "Paper indexed successfully"
    }


@router.post("/papers/{paper_id}/search")
def semantic_search(
    paper_id: UUID,
    request: SearchRequest
):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=422,
            detail="Query cannot be empty"
        )

    results = search_chunks(
        str(paper_id),
        query,
        request.top_k
    )

    if not results:
        raise HTTPException(
            status_code=404,
            detail="Paper has not been indexed"
        )

    return {
        "query": query,
        "total_results": len(results),
        "results": results
    }