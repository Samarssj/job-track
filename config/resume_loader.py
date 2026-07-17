"""
config/resume_loader.py
Handles getting resume text into config/resume.txt, whether typed/pasted
or uploaded as a PDF. Kept separate from settings.py so both the Streamlit
app and run_pipeline.py can import just this without pulling in unrelated
config constants.
"""
from pathlib import Path

RESUME_PATH = Path(__file__).parent / "resume.txt"


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Pull plain text out of an uploaded PDF resume.
    Raises ValueError with a clear message if the PDF has no extractable
    text (e.g. it's a scanned image) rather than silently returning ''."""
    import io
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages_text).strip()

    if not text:
        raise ValueError(
            "No extractable text found in this PDF — it may be a scanned "
            "image rather than a text-based PDF. Try exporting your resume "
            "as a text-based PDF, or paste the text directly instead."
        )
    return text


def save_resume_text(text: str) -> None:
    RESUME_PATH.write_text(text, encoding="utf-8")


def load_resume_text() -> str:
    if not RESUME_PATH.exists():
        return ""
    return RESUME_PATH.read_text(encoding="utf-8")


def has_resume() -> bool:
    return RESUME_PATH.exists() and bool(RESUME_PATH.read_text(encoding="utf-8").strip())
