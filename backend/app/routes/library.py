"""Local, single-user PaperLens library. Imports the existing store and index."""
from uuid import UUID
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.storage_service import UPLOAD_DIR
from app.services.vector_service import collection

router = APIRouter()
ISL_ID = "d86d2421-75d2-45a7-a2b4-1ba6155ded4b"


def pdf_path(paper_id: UUID):
    path = UPLOAD_DIR / f"{paper_id}.pdf"
    if not path.is_file() or path.is_symlink():
        raise HTTPException(404, "PDF unavailable")
    return path


@router.get("/library")
def library():
    papers = []
    for path in sorted(UPLOAD_DIR.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            key = str(UUID(path.stem))
        except ValueError:
            continue
        if path.is_symlink() or not path.is_file() or key != path.stem:
            continue
        label = path.with_suffix(".title")
        title = "Indian Sign Language Recognition" if key == ISL_ID else f"Paper {key[:8]}"
        if label.is_file() and not label.is_symlink():
            title = label.read_text(encoding="utf8").strip() or title
        ids = collection.get(where={"paper_id": key}, include=[])["ids"]
        papers.append({"id": key, "title": title, "chunks": len(ids)})
    return papers


class Label(BaseModel):
    title: str = Field(min_length=1, max_length=300)


@router.put("/library/{paper_id}")
def rename(paper_id: UUID, body: Label):
    label = pdf_path(paper_id).with_suffix(".title")
    if not body.title.strip() or label.is_symlink():
        raise HTTPException(400, "Invalid title")
    label.write_text(body.title.strip(), encoding="utf8")
    return {"title": body.title.strip()}


@router.get("/library/{paper_id}/pdf")
def read_pdf(paper_id: UUID):
    return FileResponse(pdf_path(paper_id), media_type="application/pdf",
                        headers={"Cache-Control": "private, no-store"})
