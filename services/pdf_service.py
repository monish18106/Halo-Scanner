import os
import fitz  # PyMuPDF


def convert_pdf_to_images(pdf_path):
    try:
        doc = fitz.open(pdf_path)
    except Exception:
        # Try opening as raw stream (handles some malformed PDFs)
        try:
            with open(pdf_path, "rb") as f:
                data = f.read()
            doc = fitz.open(stream=data, filetype="pdf")
        except Exception as e:
            raise ValueError(f"Cannot read PDF file. It may be corrupted or password-protected: {e}")

    pages = []

    for i in range(len(doc)):
        page = doc[i]

        # Try direct text extraction first (works for digital/text-based PDFs)
        direct_text = page.get_text("text").strip()

        # Always render image as fallback for OCR
        pix = page.get_pixmap(dpi=300)
        img_path = f"{pdf_path}_page_{i}.png"
        pix.save(img_path)

        pages.append({
            "image": img_path,
            "direct_text": direct_text if len(direct_text) > 20 else ""
        })

    doc.close()
    return pages