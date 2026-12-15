import os
import re
import shutil
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET

SUPPORTED_EXTENSIONS = (
    ".txt", ".md", ".log", ".py", ".sh", ".fish", ".json", ".csv",
    ".odt", ".docx", ".doc", ".rtf",
    ".epub", ".mobi", ".azw3", ".pdf",
)


def extract_odt_text(path: str) -> str:
    """Zero-dependency XML extraction for LibreOffice Writer (.odt) files."""
    with zipfile.ZipFile(path, "r") as zf:
        xml_bytes = zf.read("content.xml")
    root = ET.fromstring(xml_bytes)
    paragraphs = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("p", "h"):
            text = "".join(elem.itertext()).strip()
            if text:
                paragraphs.append(text)
    return "\n\n".join(paragraphs)


def extract_via_libreoffice(path: str) -> str:
    """Headless LibreOffice conversion for .docx, .doc, and .rtf files."""
    lo_bin = shutil.which("libreoffice") or shutil.which("soffice")
    if not lo_bin:
        raise RuntimeError(
            "LibreOffice is required to open .docx/.doc/.rtf files (install libreoffice-writer)."
        )
    with tempfile.TemporaryDirectory(prefix="sr_lo_") as tmpdir:
        cmd = [lo_bin, "--headless", "--convert-to", "txt:Text", "--outdir", tmpdir, path]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        base = os.path.splitext(os.path.basename(path))[0] + ".txt"
        out_txt = os.path.join(tmpdir, base)
        if not os.path.exists(out_txt):
            raise RuntimeError(f"LibreOffice did not produce text output for {os.path.basename(path)}")
        with open(out_txt, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def extract_via_calibre(path: str) -> str:
    """Calibre ebook-convert extraction for .epub, .mobi, .azw3, and .pdf files."""
    conv_bin = shutil.which("ebook-convert")
    if not conv_bin:
        raise RuntimeError(
            "Calibre's 'ebook-convert' is required for .epub/.mobi/.pdf files (install calibre)."
        )
    with tempfile.TemporaryDirectory(prefix="sr_cal_") as tmpdir:
        out_txt = os.path.join(tmpdir, "converted.txt")
        cmd = [conv_bin, path, out_txt]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if not os.path.exists(out_txt):
            raise RuntimeError(f"ebook-convert failed to extract text from {os.path.basename(path)}")
        with open(out_txt, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def clean_extracted_text(raw: str) -> str:
    """Normalize whitespace while keeping paragraph breaks readable."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_any_file(path: str) -> str:
    """Load plain text, .odt, LibreOffice docs, or Calibre ebooks into clean text."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".odt":
        raw = extract_odt_text(path)
    elif ext in (".docx", ".doc", ".rtf"):
        raw = extract_via_libreoffice(path)
    elif ext in (".epub", ".mobi", ".azw3", ".pdf"):
        raw = extract_via_calibre(path)
    else:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    return clean_extracted_text(raw)
