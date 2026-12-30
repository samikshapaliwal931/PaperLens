import pymupdf
from app.services.storage_service import UPLOAD_DIR


def extract_text(paper_id: str) -> list[dict]:

    file_path = UPLOAD_DIR / f"{paper_id}.pdf"

    if not file_path.exists():
        raise FileNotFoundError("PDF file not found")

    extracted_pages = []

    with pymupdf.open(file_path) as document:

        for page_number, page in enumerate(document, start=1):

            text = page.get_text("text")

            extracted_pages.append({
                "page_number": page_number,
                "text": text.strip()
            })

    return extracted_pages