import re


def validate_gstin(gstin):
    pattern = r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}$"
    if not gstin:
        return False
    return bool(re.match(pattern, gstin.strip().upper()))


def extract_gstins(text):
    """Extract all GSTIN numbers from OCR text. Handles common OCR misreads."""
    if not text:
        return []

    upper_text = text.upper()

    # Fix common OCR misreads before searching
    cleaned = upper_text
    for old, new in [("O", "0"), ("I", "1"), ("S", "5"), ("B", "8")]:
        # Don't replace in the alpha positions — only try all combos via regex
        pass

    # Standard GSTIN pattern
    pattern = r"\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}"
    matches = re.findall(pattern, upper_text)
    valid = [g for g in matches if validate_gstin(g)]

    # Also search with common OCR substitutions if no matches found
    if not valid:
        # Try replacing O→0 in digit positions and 0→O in alpha positions
        fixed = upper_text
        # Look for GSTIN-like patterns with OCR errors
        loose_pattern = r"[\dO]{2}[A-Z0]{5}[\dO]{4}[A-Z0]{1}[A-Z\d0]{1}[Z2]{1}[A-Z\d0]{1}"
        loose_matches = re.findall(loose_pattern, fixed)
        for m in loose_matches:
            # Try to fix it: replace O with 0 in expected digit positions, 0 with O in alpha positions
            corrected = list(m)
            for i in [0, 1, 7, 8, 9, 10]:  # digit positions
                if corrected[i] == 'O':
                    corrected[i] = '0'
            for i in [2, 3, 4, 5, 6, 11, 13]:  # alpha positions
                if i < len(corrected) and corrected[i] == '0':
                    corrected[i] = 'O'
            corrected_str = "".join(corrected)
            if validate_gstin(corrected_str) and corrected_str not in valid:
                valid.append(corrected_str)

    return valid


def validate_tax(subtotal, cgst, sgst, igst, total):
    tax = cgst + sgst + igst
    return abs((subtotal + tax) - total) < 0.01