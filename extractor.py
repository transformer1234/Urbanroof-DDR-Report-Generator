import pdfplumber
import fitz
import base64

def extract_pages(pdf_path: str) -> list[dict]:
    """
    Returns a list of pages, each with:
    { page_num, text, images: [{b64, ext, id}] }
    """
    # get images per page from PyMuPDF
    doc = fitz.open(pdf_path)
    page_images = {}
    seen_xrefs = set()

    for page_num in range(len(doc)):
        page = doc[page_num]
        imgs = []
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                base_image = doc.extract_image(xref)
                if len(base_image["image"]) < 5000:  # skip tiny icons
                    continue
                imgs.append({
                    "b64": base64.b64encode(base_image["image"]).decode(),
                    "ext": base_image["ext"],
                    "id": f"p{page_num+1}_i{img_index}"
                })
            except Exception:
                continue
        page_images[page_num] = imgs
    doc.close()

    # get text per page from pdfplumber
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append({
                "page_num": i + 1,
                "text": text.strip(),
                "images": page_images.get(i, [])
            })

    return pages


def pages_to_full_text(pages: list[dict]) -> str:
    """Flatten pages to a single string with page markers for LLM."""
    parts = []
    for p in pages:
        if p["text"]:
            parts.append(f"[PAGE {p['page_num']}]\n{p['text']}")
    return "\n\n".join(parts)