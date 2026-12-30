from app.services.text_service import clean_text, fix_hyphens
from app.services.chunking_service import chunk_pages

from fastapi import APIRouter, HTTPException
from uuid import UUID
from app.services.pdf_service import extract_text


router = APIRouter()


@router.get("/papers/{paper_id}/text")
def get_paper_text(paper_id: UUID):

    try:
        pages = extract_text(str(paper_id))

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Research paper not found"
        )

    return {
        "paper_id": str(paper_id),
        "total_pages": len(pages),
        "total_characters": sum(
            len(page["text"]) for page in pages
        ),
        "total_words": sum(
            len(page["text"].split()) for page in pages
        ),
        "pages": pages
    }
@router.get("/papers/{paper_id}/chunks")
def get_paper_chunks(paper_id: UUID):

    try:
        pages = extract_text(str(paper_id))

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Research paper not found"
        )

    # Preprocess extracted pages
    processed_pages = [
        {
            "page_number": p["page_number"],
            "text": fix_hyphens(
                clean_text(
                    p["text"],
                    p["page_number"]
                )
            )
        }
        for p in pages
    ]

    # Generate optimized chunks
    chunks = chunk_pages(processed_pages)

    # Calculate chunk statistics
    sizes = [
        c["end"] - c["start"]
        for c in chunks
    ]

    return {
        "paper_id": str(paper_id),
        "total_pages": len(pages),
        "total_chunks": len(chunks),
        "smallest_chunk_words": min(sizes, default=0),
        "largest_chunk_words": max(sizes, default=0),
        "chunks": chunks
    }