from paddleocr import PaddleOCR

# Lazy load OCR to avoid blocking on import
_ocr = None

def _get_ocr():
    """Initialize OCR on first use (lazy loading)."""
    global _ocr
    if _ocr is None:
        _ocr = PaddleOCR(lang="en", show_log=False, use_angle_cls=True)
    return _ocr


def _parse_result(result):
    """Parse PaddleOCR output into ordered text lines and confidence metrics."""
    if not result:
        return {
            "text": "",
            "avg_confidence": 0.0,
            "line_count": 0,
            "char_count": 0,
            "word_count": 0,
        }

    lines = []
    confidences = []

    for page in result:
        if page is None:
            continue

        sorted_words = sorted(page, key=lambda w: (w[0][0][1], w[0][0][0]) if w and w[0] else (0, 0))

        heights = []
        for w in sorted_words:
            if w and w[0] and len(w[0]) >= 4:
                h = abs(w[0][3][1] - w[0][0][1])
                if h > 0:
                    heights.append(h)
        avg_height = sum(heights) / len(heights) if heights else 20
        line_threshold = max(avg_height * 0.6, 10)

        current_line = []
        last_y = None
        for word in sorted_words:
            if not word or len(word) < 2 or not word[1]:
                continue

            text = str(word[1][0]).strip()
            conf = float(word[1][1]) if len(word[1]) > 1 else 0.0
            if not text:
                continue

            y = word[0][0][1]
            if last_y is not None and abs(y - last_y) > line_threshold:
                current_line.sort(key=lambda w: w[1])
                lines.append(" ".join(w[0] for w in current_line))
                current_line = []

            current_line.append((text, word[0][0][0]))
            confidences.append(conf)
            last_y = y

        if current_line:
            current_line.sort(key=lambda w: w[1])
            lines.append(" ".join(w[0] for w in current_line))

    text_out = "\n".join(lines)
    avg_conf = (sum(confidences) / len(confidences)) if confidences else 0.0

    return {
        "text": text_out,
        "avg_confidence": round(avg_conf, 4),
        "line_count": len(lines),
        "char_count": len(text_out),
        "word_count": len(confidences),
    }


def extract_text_details(image_path):
    """Extract OCR text with confidence metadata for robust fallback decisions."""
    ocr = _get_ocr()
    try:
        result = ocr.ocr(image_path, cls=True)
    except Exception as e:
        print(f"OCR error for {image_path}: {e}")
        return {
            "text": "",
            "avg_confidence": 0.0,
            "line_count": 0,
            "char_count": 0,
            "word_count": 0,
            "error": str(e),
        }

    parsed = _parse_result(result)
    parsed["error"] = None
    return parsed


def extract_text(image_path):
    """Extract text from image using PaddleOCR. Returns raw text string."""
    return extract_text_details(image_path).get("text", "")