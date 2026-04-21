import os
import cv2
import numpy as np
from PIL import Image


def _convert_to_supported_image(image_path):
    """Convert unsupported formats to PNG and return a readable image path."""
    ext = os.path.splitext(image_path)[1].lower()
    if ext in (".heic", ".heif"):
        from pillow_heif import register_heif_opener
        register_heif_opener()
        pil_img = Image.open(image_path)
        if pil_img.mode not in ("RGB", "L"):
            pil_img = pil_img.convert("RGB")
        base = os.path.splitext(image_path)[0]
        converted_path = f"{base}_converted.png"
        pil_img.save(converted_path, "PNG")
        pil_img.close()
        return converted_path

    if ext in (".tiff", ".tif", ".webp", ".bmp"):
        pil_img = Image.open(image_path)
        if pil_img.mode not in ("RGB", "L"):
            pil_img = pil_img.convert("RGB")
        base = os.path.splitext(image_path)[0]
        converted_path = f"{base}_converted.png"
        pil_img.save(converted_path, "PNG")
        pil_img.close()
        return converted_path

    return image_path


def _read_image_with_fallback(image_path):
    img = cv2.imread(image_path)
    if img is not None:
        return img, image_path

    # Fallback: try PIL -> save as PNG -> re-read via OpenCV
    pil_img = Image.open(image_path)
    if pil_img.mode not in ("RGB", "L"):
        pil_img = pil_img.convert("RGB")
    base = os.path.splitext(image_path)[0]
    fallback_path = f"{base}_fallback.png"
    pil_img.save(fallback_path, "PNG")
    pil_img.close()
    img = cv2.imread(fallback_path)
    return img, fallback_path


def _apply_mode(gray_img, mode):
    """Apply a preprocessing mode optimized for OCR robustness."""
    mode = (mode or "standard").lower()

    if mode == "adaptive":
        denoised = cv2.fastNlMeansDenoising(gray_img, None, 8, 7, 21)
        return cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            12,
        )

    if mode == "otsu":
        blurred = cv2.GaussianBlur(gray_img, (3, 3), 0)
        _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary

    if mode == "clahe":
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        contrasted = clahe.apply(gray_img)
        return cv2.fastNlMeansDenoising(contrasted, None, 8, 7, 21)

    # Default: standard
    return gray_img


def preprocess_image(image_path, is_pdf_render=False, mode="standard"):
    """
    Smart preprocessing: convert to standard format, resize if needed,
    convert to grayscale (removes colored backgrounds that confuse OCR),
    denoise if needed, and sharpen.
    """
    try:
        image_path = _convert_to_supported_image(image_path)
        img, resolved_path = _read_image_with_fallback(image_path)
        if img is None:
            return image_path
        image_path = resolved_path

        h, w = img.shape[:2]

        # 1. Resize if too small (helps OCR accuracy)
        if max(h, w) < 1000:
            scale = 1500 / max(h, w)
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            h, w = img.shape[:2]

        # 2. Cap size if too large (prevents PaddleOCR crashes)
        if max(h, w) > 6000:
            scale = 6000 / max(h, w)
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            h, w = img.shape[:2]

        # 3. Convert to grayscale — removes colored backgrounds that destroy OCR
        if len(img.shape) == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # 4. Light denoise for scanned/photo images only
        if not is_pdf_render:
            img = cv2.fastNlMeansDenoising(img, None, 10, 7, 21)

        # 5. Sharpen only small/low-res images; high-res already has enough detail
        if max(h, w) < 2000:
            kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
            img = cv2.filter2D(img, -1, kernel)

        # 6. Apply a specific OCR strategy (standard/adaptive/otsu/clahe)
        img = _apply_mode(img, mode)

        base, _ = os.path.splitext(image_path)
        suffix = mode.lower() if mode else "standard"
        processed_path = f"{base}_processed_{suffix}.png"

        cv2.imwrite(processed_path, img)
        return processed_path

    except Exception as e:
        print(f"Preprocess error for {image_path}: {e}")
        return image_path