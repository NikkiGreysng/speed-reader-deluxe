import os
import re
import subprocess
import tempfile
from PIL import Image, ImageOps, ImageEnhance


def preprocess_for_ocr(image_path):
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img)
    gray = ImageOps.grayscale(img)
    boosted = ImageEnhance.Contrast(gray).enhance(2.0)
    sharp = ImageEnhance.Sharpness(boosted).enhance(1.5)
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    sharp.save(tmp.name, "PNG")
    tmp.close()
    return tmp.name


def clean_ocr_text(raw_text):
    text = re.sub(r"-\s*\n\s*", "", raw_text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n\n", text)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    return text.strip()


def ocr_image_file(image_path):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
    cleaned_img = preprocess_for_ocr(image_path)
    try:
        res = subprocess.run(
            ["tesseract", cleaned_img, "stdout", "--psm", "3"],
            capture_output=True,
            text=True,
            check=True,
        )
        return clean_ocr_text(res.stdout)
    finally:
        if os.path.exists(cleaned_img):
            os.remove(cleaned_img)


def capture_and_ocr_webcam():
    snap = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    snap.close()
    try:
        subprocess.run(
            ["fswebcam", "-r", "1280x720", "--no-banner", "-S", "10", snap.name],
            capture_output=True,
            text=True,
            check=True,
        )
        return ocr_image_file(snap.name)
    finally:
        if os.path.exists(snap.name):
            os.remove(snap.name)

