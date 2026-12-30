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