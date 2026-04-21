import os
import uuid
from werkzeug.utils import secure_filename
from config import Config


def detect_file_type(filepath):
    """Detect actual file type from magic bytes. Returns None if unrecognized."""
    try:
        with open(filepath, "rb") as f:
            header = f.read(16)
    except Exception:
        return None

    if len(header) < 4:
        return None

    if header[:4] == b"%PDF":
        return "pdf"
    if header[:4] == b"\x89PNG":
        return "png"
    if header[:3] == b"\xff\xd8\xff":
        return "jpg"
    if header[:4] == b"RIFF" and len(header) >= 12 and header[8:12] == b"WEBP":
        return "webp"
    if header[:4] in (b"II\x2a\x00", b"MM\x00\x2a"):
        return "tiff"
    # HEIC/HEIF: ftyp box with heic/heif/mif1 brand
    if header[4:8] == b"ftyp":
        brand = header[8:12].lower()
        if brand in (b"heic", b"heif", b"mif1", b"msf1", b"heix"):
            return "heic"

    if header[:4] == b"PK\x03\x04":
        import zipfile
        try:
            with zipfile.ZipFile(filepath) as zf:
                names = zf.namelist()
                if any("word/" in n for n in names):
                    return "docx"
                if any("xl/" in n for n in names):
                    return "xlsx"
        except zipfile.BadZipFile:
            return None
        return "docx"

    return None


def validate_file_integrity(filepath, file_type):
    """Try opening the file to confirm it's not corrupted. Returns (ok, error_msg)."""
    try:
        if file_type == "pdf":
            import fitz
            doc = fitz.open(filepath)
            if len(doc) == 0:
                doc.close()
                return False, "PDF has no pages"
            doc.close()

        elif file_type in ("heic", "heif"):
            from pillow_heif import register_heif_opener
            register_heif_opener()
            from PIL import Image
            img = Image.open(filepath)
            img.verify()

        elif file_type in ("png", "jpg", "jpeg", "webp", "tiff"):
            import cv2
            img = cv2.imread(filepath)
            if img is None:
                # Try with PIL as fallback
                from PIL import Image
                img = Image.open(filepath)
                img.verify()

        elif file_type in ("docx", "doc"):
            from docx import Document
            Document(filepath)

        elif file_type in ("xlsx", "xls"):
            import openpyxl
            openpyxl.load_workbook(filepath, data_only=True)

        return True, None

    except Exception as e:
        return False, str(e)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def save_file(file):
    """Save uploaded file with unique name. Returns (filepath, detected_type, error)."""
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    original = secure_filename(file.filename)
    ext = original.rsplit(".", 1)[1].lower() if "." in original else ""
    unique_id = uuid.uuid4().hex
    path = os.path.join(Config.UPLOAD_FOLDER, f"{unique_id}.{ext}")
    file.save(path)

    # Detect real file type
    actual_type = detect_file_type(path)
    if not actual_type:
        os.remove(path)
        return None, None, "File is corrupted or format not recognized"

    # Rename if extension doesn't match actual content
    if actual_type != ext:
        new_path = os.path.join(Config.UPLOAD_FOLDER, f"{unique_id}.{actual_type}")
        os.rename(path, new_path)
        path = new_path

    # Validate file integrity
    ok, err = validate_file_integrity(path, actual_type)
    if not ok:
        os.remove(path)
        return None, None, f"File is corrupted: {err}"

    return path, actual_type, None


def get_file_extension(filepath):
    return filepath.rsplit(".", 1)[1].lower() if "." in filepath else ""