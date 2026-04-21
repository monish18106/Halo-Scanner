import json
import re
from groq import Groq
from config import Config

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=Config.GROQ_API_KEY)
    return _client


def _compact_ocr_text(ocr_text, max_chars=12000):
    """Limit OCR payload size to reduce LLM latency while keeping key context."""
    cleaned = (ocr_text or "").strip()
    if len(cleaned) <= max_chars:
        return cleaned

    head = cleaned[:9000]
    tail = cleaned[-2500:]
    return f"{head}\n\n[TRUNCATED FOR SPEED]\n\n{tail}"


def extract_invoice_data(ocr_text, detected_gstins=None):

    if not ocr_text or not ocr_text.strip():
        return {"error": "No text could be extracted from this page. The image may be unreadable.", "parse_error": True}

    compact_text = _compact_ocr_text(ocr_text)

    gstin_hint = ""
    if detected_gstins:
        gstin_hint = f"\nGSTIN numbers detected in invoice: {', '.join(detected_gstins)}\n"

    prompt = f"""You are an expert invoice data extractor. Extract all invoice information from the OCR text below.
{gstin_hint}
IMPORTANT RULES:
- The OCR text may contain table headers mixed with values (e.g. "Name & Address Of Buyer Shipped To Invoice No." is a HEADER, not a value).
- "Invoice No." or "Invoice Number" is a LABEL. The actual invoice number is the numeric/alphanumeric VALUE next to it (e.g. "1", "16058", "INV-001").
- If you see "Invoice No." as part of a header row without a clear numeric value, set invoice_number to null.
- Buyer name and Shipped To are DIFFERENT entities. "Name & Address Of Buyer" is a section header — the buyer details follow under it. "Shipped To" is a separate section.
- Vendor is the company ISSUING the invoice (usually at the top, e.g. the company logo/name).
- GSTIN format: 2 digits + 5 letters + 4 digits + 1 letter + 1 alphanumeric + Z + 1 alphanumeric.

Return ONLY a valid JSON object (no markdown, no explanation, no extra text) with these exact keys:
{{
  "invoice_number": "string or null",
  "invoice_date": "string (DD/MM/YYYY) or null",
  "vendor_name": "string or null",
  "vendor_address": "string or null",
  "vendor_gstin": "string or null",
  "buyer_name": "string or null",
  "buyer_address": "string or null",
  "buyer_gstin": "string or null",
  "shipped_to_name": "string or null",
  "shipped_to_address": "string or null",
  "items": [
    {{
      "description": "string",
      "hsn_code": "string or null",
      "quantity": "number or null",
      "unit_price": "number or null",
      "amount": "number or null"
    }}
  ],
  "subtotal": "number or null",
  "cgst": "number or null",
  "sgst": "number or null",
  "igst": "number or null",
  "total_tax": "number or null",
  "total_amount": "number or null",
  "payment_terms": "string or null",
  "due_date": "string or null",
  "bank_details": "string or null"
}}

If a field is not found in the text, set it to null.
For numbers, use numeric values (not strings).
For items, extract all line items found.
Do NOT use table header text as field values.

OCR Text:
{compact_text}
"""

    if not Config.GROQ_API_KEY:
        return {
            "error": "LLM API key is not configured.",
            "parse_error": True,
            "raw_response": None,
        }

    try:
        client = _get_client()
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are an invoice data extraction assistant. Always respond with valid JSON only. No markdown formatting, no code blocks, no explanations."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
            max_tokens=1800
        )
        raw = response.choices[0].message.content.strip()
        data = parse_llm_json(raw)
        return _clean_invoice_data(data)
    except Exception as e:
        return {
            "error": f"LLM extraction failed: {str(e)}",
            "parse_error": True,
            "raw_response": None,
        }


# Keywords that indicate the LLM returned header text instead of an actual value
_HEADER_KEYWORDS = [
    "name & address", "shipped to", "buyer", "seller",
    "invoice no", "dated", "layout", "description of goods",
    "particulars", "bill to", "consignee", "hsn",
]


def _clean_invoice_data(data):
    """Post-process LLM output to fix common extraction errors."""
    if not isinstance(data, dict) or data.get("parse_error"):
        return data

    inv_num = data.get("invoice_number")
    if inv_num and isinstance(inv_num, str):
        inv_lower = inv_num.lower()
        # Reject if it contains header keywords (LLM grabbed a label)
        if any(kw in inv_lower for kw in _HEADER_KEYWORDS):
            data["invoice_number"] = None
        # Reject if it's unreasonably long (real invoice numbers are short)
        elif len(inv_num) > 30:
            data["invoice_number"] = None

    return data


def parse_llm_json(raw_text):
    """Parse JSON from LLM response, handling markdown code blocks."""
    text = raw_text.strip()

    # Remove markdown code blocks if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        return {"raw_response": raw_text, "parse_error": True}