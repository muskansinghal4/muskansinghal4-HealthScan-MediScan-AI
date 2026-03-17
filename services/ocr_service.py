import fitz
import pytesseract
from PIL import Image, ImageFilter, ImageEnhance
import re
import os


def extract_text(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        text = _extract_from_pdf(file_path)
    elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
        text = _extract_from_image(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    cleaned = _clean_text(text)
    if not cleaned.strip():
        raise ValueError("No readable text found in file")
    return cleaned


def _extract_from_pdf(path):
    doc = fitz.open(path)
    text = ""
    for page in doc:
        text += page.get_text("text") + "\n"
    doc.close()
    return text


def _extract_from_image(path):
    img = Image.open(path).convert("L")
    img = ImageEnhance.Contrast(img).enhance(2)
    img = img.filter(ImageFilter.SHARPEN)
    return pytesseract.image_to_string(img, config="--psm 6")


def _clean_text(text):
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [l for l in text.split("\n") if l.strip()]
    return "\n".join(lines)
