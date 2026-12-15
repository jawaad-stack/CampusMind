"""Real OCR and PDF text extraction service using Tesseract OCR, Pillow, and PyMuPDF."""

import io
import os
import shutil

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
SUPPORTED_PDF_EXTENSIONS = {".pdf"}


def find_tesseract_executable():
    """Locate the Tesseract OCR executable on Windows or PATH."""
    found = shutil.which("tesseract")
    if found:
        return found

    common_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for path in common_paths:
        if os.path.exists(path):
            return path
    return None


def configure_tesseract():
    """Configure pytesseract with the installed Tesseract executable path."""
    exe_path = find_tesseract_executable()
    if not exe_path:
        raise FileNotFoundError(
            "Tesseract OCR executable was not found. Please install Tesseract OCR and add it to PATH."
        )
    pytesseract.pytesseract.tesseract_cmd = exe_path
    return exe_path


def preprocess_image_for_ocr(pil_image):
    """Apply simple preprocessing (RGB/grayscale + contrast + gentle upscale if small) to improve OCR."""
    gray = ImageOps.grayscale(pil_image)
    enhanced = ImageOps.autocontrast(gray)

    # Upscale small images so Tesseract can read small fonts more accurately.
    width, height = enhanced.size
    if width < 900:
        scale = 2
        enhanced = enhanced.resize((width * scale, height * scale), Image.Resampling.LANCZOS)
    return enhanced


def extract_text_from_image_bytes(image_bytes):
    """Run Tesseract OCR on image bytes and return (text, pil_image, info_message)."""
    configure_tesseract()
    try:
        pil_image = Image.open(io.BytesIO(image_bytes))
        pil_image.load()
        display_image = pil_image.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Unable to open image. The file may be corrupted or not a valid JPG/PNG image.") from exc

    processed = preprocess_image_for_ocr(display_image)
    extracted_text = pytesseract.image_to_string(processed, lang="eng").strip()

    if not extracted_text:
        raise ValueError(
            "No readable text could be extracted from this image. "
            "It may be blank, too blurry, or low resolution."
        )

    return extracted_text, display_image, "Extracted using Tesseract OCR."


def extract_text_from_pdf_bytes(pdf_bytes):
    """Extract selectable text from PDF pages, falling back to Tesseract OCR for scanned pages."""
    configure_tesseract()
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError("Unable to open PDF. The file may be corrupted or encrypted.") from exc

    if doc.page_count == 0:
        doc.close()
        raise ValueError("The uploaded PDF contains 0 pages.")

    page_texts = []
    preview_images = []
    extraction_notes = []

    try:
        for page_index in range(doc.page_count):
            page = doc[page_index]
            # Render page image both for preview and potential OCR fallback.
            pix = page.get_pixmap(dpi=200)
            page_img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            preview_images.append(page_img)

            direct_text = page.get_text("text").strip()
            if len(direct_text) >= 20:
                page_texts.append(direct_text)
                extraction_notes.append(f"Page {page_index + 1}: Direct PDF text")
            else:
                processed = preprocess_image_for_ocr(page_img)
                ocr_text = pytesseract.image_to_string(processed, lang="eng").strip()
                if ocr_text:
                    page_texts.append(ocr_text)
                    extraction_notes.append(f"Page {page_index + 1}: Scanned page (Tesseract OCR)")
                else:
                    extraction_notes.append(f"Page {page_index + 1}: No readable text found")
    finally:
        doc.close()

    combined_text = "\n\n".join(t for t in page_texts if t).strip()
    if not combined_text:
        raise ValueError(
            "No readable text was found in this PDF (neither selectable text nor OCR-readable scans)."
        )

    method_summary = " | ".join(extraction_notes)
    return combined_text, preview_images, method_summary


def extract_document_content(filename, file_bytes):
    """
    Dispatch extraction based on file extension (.jpg, .jpeg, .png, .pdf).
    Returns a dictionary with keys: text, file_type, preview_images, method_summary.
    """
    if not filename or not file_bytes:
        raise ValueError("Please upload a non-empty JPG, PNG, or PDF file.")

    ext = os.path.splitext(filename)[1].lower()
    if ext in SUPPORTED_IMAGE_EXTENSIONS:
        text, image, summary = extract_text_from_image_bytes(file_bytes)
        return {
            "text": text,
            "file_type": ext.lstrip(".").upper(),
            "preview_images": [image],
            "method_summary": summary,
        }
    if ext in SUPPORTED_PDF_EXTENSIONS:
        text, images, summary = extract_text_from_pdf_bytes(file_bytes)
        return {
            "text": text,
            "file_type": "PDF",
            "preview_images": images,
            "method_summary": summary,
        }

    raise ValueError(
        f"Unsupported file format '{ext or 'unknown'}'. Supported formats: JPG, JPEG, PNG, PDF."
    )
