import pdfplumber
import fitz  # PyMuPDF
import base64
from pathlib import Path


def extract_text(pdf_path: str) -> str:
    """Extract all text from a PDF, page by page with page markers."""
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(f"[PAGE {i+1}]\n{page_text.strip()}")
    return "\n\n".join(text_parts)


def extract_images(pdf_path: str) -> list[dict]:
    """
    Extract all images from a PDF.
    Returns list of dicts: {page, index, b64, ext}
    """
    doc = fitz.open(pdf_path)
    images = []
    seen_xrefs = set()

    for page_num in range(len(doc)):
        page = doc[page_num]
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            if xref in seen_xrefs:
                continue  # skip duplicate embedded images
            seen_xrefs.add(xref)

            try:
                base_image = doc.extract_image(xref)
                img_bytes = base_image["image"]
                ext = base_image["ext"]  # e.g. "jpeg", "png"

                # skip tiny images (icons, logos) — less than 5KB
                if len(img_bytes) < 5000:
                    continue

                b64 = base64.b64encode(img_bytes).decode("utf-8")
                images.append({
                    "page": page_num + 1,  # 1-indexed
                    "index": img_index,
                    "b64": b64,
                    "ext": ext,
                    "id": f"p{page_num+1}_i{img_index}"
                })
            except Exception:
                continue  # skip unreadable images

    doc.close()
    return images


def extract_all(pdf_path: str) -> dict:
    """Convenience wrapper — returns text + images from one PDF."""
    return {
        "text": extract_text(pdf_path),
        "images": extract_images(pdf_path)
    }