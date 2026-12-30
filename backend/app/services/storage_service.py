from pathlib import Path
from uuid import uuid4


UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_pdf(contents: bytes) -> str:

    paper_id = str(uuid4())

    file_path = UPLOAD_DIR / f"{paper_id}.pdf"

    with file_path.open("xb") as pdf_file:
        pdf_file.write(contents)

    return paper_id