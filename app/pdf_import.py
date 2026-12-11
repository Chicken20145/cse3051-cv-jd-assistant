"""Shared text-layer PDF validation and extraction without persisting raw files."""
import io

from fastapi import HTTPException
from pypdf import PdfReader

from app.security import fail


def extract_pdf_text(file):
    if not (file.filename or "").lower().endswith(".pdf"):
        fail(415, "UNSUPPORTED_FILE", "Chỉ hỗ trợ PDF có lớp chữ; văn bản nhập bằng JSON.")
    content = file.file.read(2 * 1024 * 1024 + 1)
    if len(content) > 2 * 1024 * 1024:
        fail(413, "PDF_TOO_LARGE", "PDF vượt giới hạn 2 MiB.")
    if not content.startswith(b"%PDF-"):
        fail(422, "INVALID_PDF", "PDF rỗng hoặc sai định dạng.")
    try:
        reader = PdfReader(io.BytesIO(content), strict=True)
        if reader.is_encrypted or len(reader.pages) > 30:
            fail(422, "UNSUPPORTED_PDF", "Không hỗ trợ PDF mã hóa hoặc quá 30 trang.")
        texts = []
        for page in reader.pages:
            texts.append(page.extract_text() or "")
            if sum(map(len, texts)) > 20000:
                fail(422, "TEXT_TOO_LONG", "Nội dung vượt giới hạn 20.000 ký tự.")
        text = "\n".join(texts).strip()
    except HTTPException:
        raise
    except Exception:
        fail(422, "INVALID_PDF", "Không đọc được cấu trúc PDF.")
    if not text:
        fail(422, "PDF_NO_TEXT", "PDF không có lớp chữ; chưa hỗ trợ OCR.")
    return text
