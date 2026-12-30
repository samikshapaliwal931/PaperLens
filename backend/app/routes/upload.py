from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.concurrency import run_in_threadpool
from app.services.storage_service import save_pdf

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload", status_code=201)
async def upload_pdf(file: UploadFile = File(...)):

    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Read file contents
    contents = await file.read(MAX_FILE_SIZE + 1)

    # Validate file size
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MiB limit"
        )

    # Validate PDF header
    if not contents.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    # Save PDF locally
    paper_id = await run_in_threadpool(save_pdf, contents)

    return {
        "paper_id": paper_id,
        "filename": file.filename,
        "content_type": file.content_type,
        "file_size_bytes": len(contents),
        "message": "PDF uploaded and saved successfully"
    }