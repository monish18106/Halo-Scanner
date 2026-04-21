import os
import json
import io
import zipfile
from flask import Blueprint, request, jsonify, send_file

from services.file_service import save_file, allowed_file, get_file_extension
from services.pdf_service import convert_pdf_to_images
from services.docx_service import convert_docx_to_images, convert_excel_to_images
from services.preprocess_service import preprocess_image
from services.llm_service import extract_invoice_data
from services.validation_service import extract_gstins, validate_gstin
from services.export_service import export_json, export_pdf
from models.invoice import save_invoice, collection
from config import Config

invoice_routes = Blueprint("invoice_routes", __name__)


def _ocr_quality_score(ocr_meta):
    """Compute a quality score for OCR output to choose best candidate."""
    if not isinstance(ocr_meta, dict):
        return 0.0

    conf = float(ocr_meta.get("avg_confidence", 0.0) or 0.0)
    chars = int(ocr_meta.get("char_count", 0) or 0)
    words = int(ocr_meta.get("word_count", 0) or 0)
    lines = int(ocr_meta.get("line_count", 0) or 0)

    # Normalize size-related signals so confidence remains dominant.
    char_score = min(chars / 1400.0, 1.0)
    word_score = min(words / 220.0, 1.0)
    line_score = min(lines / 55.0, 1.0)

    return (conf * 0.62) + (char_score * 0.22) + (word_score * 0.10) + (line_score * 0.06)


def _extract_best_ocr(img_path, file_type, preprocess_image, extract_text_details):
    """Run OCR with a fast-path and only use expensive fallbacks when needed."""
    candidates = []
    is_pdf = (file_type == "pdf")

    # 1) Fast default path: standard preprocessing is usually the best/time-efficient tradeoff.
    standard_path = preprocess_image(img_path, is_pdf_render=is_pdf, mode="standard")
    standard = extract_text_details(standard_path)
    standard["strategy"] = "preprocess_standard"
    standard["image_path"] = standard_path
    standard["score"] = _ocr_quality_score(standard)
    candidates.append(standard)

    fast_good_enough = (
        standard.get("score", 0.0) >= 0.76
        and standard.get("char_count", 0) >= 700
        and standard.get("line_count", 0) >= 8
    )
    if fast_good_enough:
        return standard, candidates

    # 2) Fallback baseline on original image.
    baseline = extract_text_details(img_path)
    baseline["strategy"] = "original"
    baseline["image_path"] = img_path
    baseline["score"] = _ocr_quality_score(baseline)
    candidates.append(baseline)

    # If either standard or baseline is already adequate, skip heavy extra passes.
    quick_best = max(candidates, key=lambda c: c.get("score", 0.0))
    quick_good_enough = (
        quick_best.get("score", 0.0) >= 0.72
        and quick_best.get("char_count", 0) >= 500
    )
    if quick_good_enough:
        return quick_best, candidates

    # 3) Only then run expensive alternative modes.
    for mode in ["adaptive", "otsu", "clahe"]:
        try:
            processed_path = preprocess_image(img_path, is_pdf_render=is_pdf, mode=mode)
            meta = extract_text_details(processed_path)
            meta["strategy"] = f"preprocess_{mode}"
            meta["image_path"] = processed_path
            meta["score"] = _ocr_quality_score(meta)
            candidates.append(meta)
        except Exception as e:
            candidates.append({
                "text": "",
                "avg_confidence": 0.0,
                "line_count": 0,
                "char_count": 0,
                "word_count": 0,
                "error": str(e),
                "strategy": f"preprocess_{mode}",
                "image_path": img_path,
                "score": 0.0,
            })

    best = max(candidates, key=lambda c: c.get("score", 0.0)) if candidates else standard
    return best, candidates


def convert_to_images(filepath, file_type):
    """Convert any supported file to list of page dicts.
    Each dict has 'image' (path) and optionally 'direct_text' (for digital PDFs)."""
    if file_type == "pdf":
        return convert_pdf_to_images(filepath)
    elif file_type in ("docx", "doc"):
        return [{"image": p, "direct_text": ""} for p in convert_docx_to_images(filepath)]
    elif file_type in ("xlsx", "xls"):
        return [{"image": p, "direct_text": ""} for p in convert_excel_to_images(filepath)]
    else:
        return [{"image": filepath, "direct_text": ""}]


@invoice_routes.route("/upload", methods=["POST"])
def upload_invoice():
    from services.ocr_service import extract_text_details
    
    try:
        # --- Step 1: Validate upload ---
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No file selected"}), 400

        if not allowed_file(file.filename):
            allowed = ", ".join(sorted(Config.ALLOWED_EXTENSIONS))
            return jsonify({"error": "File type not supported. Allowed: " + allowed}), 400

        export_format = request.form.get("export_format", "json")

        # --- Step 2: Save & detect real type + corruption check ---
        filepath, file_type, error = save_file(file)
        if error:
            return jsonify({"error": error}), 400

        # --- Step 3: Convert to images ---
        images = convert_to_images(filepath, file_type)
        if not images:
            return jsonify({"error": "No pages found in file"}), 400

        # --- Step 4: Process each page ---
        pages = []
        all_gstins = []

        for page_num, page_info in enumerate(images, 1):
            img_path = page_info["image"]
            direct_text = page_info.get("direct_text", "")

            # Use direct text from PDF if available (much more accurate than OCR)
            if direct_text:
                ocr_text = direct_text
                ocr_meta = {
                    "strategy": "pdf_direct_text",
                    "avg_confidence": 1.0,
                    "line_count": len([ln for ln in direct_text.splitlines() if ln.strip()]),
                    "char_count": len(direct_text),
                    "word_count": len(direct_text.split()),
                    "score": 1.0,
                }
            else:
                best_ocr, _all_candidates = _extract_best_ocr(
                    img_path=img_path,
                    file_type=file_type,
                    preprocess_image=preprocess_image,
                    extract_text_details=extract_text_details,
                )
                ocr_text = (best_ocr.get("text") or "").strip()
                ocr_meta = {
                    "strategy": best_ocr.get("strategy"),
                    "avg_confidence": best_ocr.get("avg_confidence", 0.0),
                    "line_count": best_ocr.get("line_count", 0),
                    "char_count": best_ocr.get("char_count", 0),
                    "word_count": best_ocr.get("word_count", 0),
                    "score": round(best_ocr.get("score", 0.0), 4),
                }

            if not ocr_text:
                ocr_text = ""

            # GSTIN detection per page
            page_gstins = extract_gstins(ocr_text)
            all_gstins.extend(page_gstins)

            gstin_status = {
                "found": len(page_gstins) > 0,
                "gstins": page_gstins,
                "valid": all(validate_gstin(g) for g in page_gstins) if page_gstins else None,
                "message": (
                    f"GSTIN found: {', '.join(page_gstins)}"
                    if page_gstins
                    else "GSTIN not present in this page"
                )
            }

            # LLM extraction
            page_data = extract_invoice_data(ocr_text, page_gstins)

            if isinstance(page_data, dict) and page_data.get("parse_error"):
                page_data["warning"] = "OCR text was extracted but JSON parsing failed. Try a cleaner image or higher resolution."

            if isinstance(page_data, dict) and page_data.get("error") and not ocr_text:
                page_data["warning"] = "No readable text detected. Capture a sharper image with better lighting and no blur."

            pages.append({
                "page": page_num,
                "ocr_text": ocr_text,
                "ocr_meta": ocr_meta,
                "gstin": gstin_status,
                "data": page_data
            })

        # --- Step 5: Build final result ---
        # Deduplicate GSTINs across all pages
        unique_gstins = list(dict.fromkeys(all_gstins))

        result_data = {
            "source_file": file.filename,
            "file_type": file_type,
            "total_pages": len(pages),
            "gstin_summary": {
                "found": len(unique_gstins) > 0,
                "gstins": unique_gstins,
                "all_valid": all(validate_gstin(g) for g in unique_gstins) if unique_gstins else None,
                "message": (
                    f"GSTIN found: {', '.join(unique_gstins)}"
                    if unique_gstins
                    else "GSTIN not present in invoice"
                )
            },
            "pages": pages
        }

        # --- Step 6: Save to MongoDB ---
        invoice_id = save_invoice({"data": result_data})

        # --- Step 7: Export both formats so dashboard links always work ---
        combined = _combine_pages(pages)
        export_json(combined, invoice_id)
        export_pdf(combined, invoice_id)

        return jsonify({
            "invoice_id": invoice_id,
            "data": result_data,
            "export_format": export_format,
            "download_url": f"/download/{invoice_id}/{export_format}"
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


def _combine_pages(pages):
    """Combine multi-page data into single dict for export."""
    if len(pages) == 1:
        return pages[0].get("data", {}) if isinstance(pages[0].get("data"), dict) else {}

    combined = {}
    for page in pages:
        page_data = page.get("data", {})
        if not isinstance(page_data, dict):
            continue
        for key, val in page_data.items():
            if key == "items":
                combined.setdefault("items", [])
                if isinstance(val, list):
                    combined["items"].extend(val)
            elif val is not None and not combined.get(key):
                combined[key] = val
    return combined


@invoice_routes.route("/download/<invoice_id>/<fmt>")
def download_export(invoice_id, fmt):
    if fmt == "pdf":
        path = os.path.join(Config.EXPORT_FOLDER, f"{invoice_id}.pdf")
    elif fmt == "json":
        path = os.path.join(Config.EXPORT_FOLDER, f"{invoice_id}.json")
    else:
        return jsonify({"error": "Invalid format"}), 400

    if not os.path.exists(path):
        return jsonify({"error": "File not found"}), 404

    return send_file(path, as_attachment=True)


@invoice_routes.route("/download/<invoice_id>/json-page/<int:page_num>")
def download_page_json(invoice_id, page_num):
    """Download JSON for a single page."""
    from bson.objectid import ObjectId
    invoice = collection.find_one({"_id": ObjectId(invoice_id)})
    if not invoice:
        return jsonify({"error": "Invoice not found"}), 404

    data = invoice.get("data", {})
    pages = data.get("pages", []) if isinstance(data, dict) else []

    page = None
    for p in pages:
        if p.get("page") == page_num:
            page = p
            break

    if not page:
        return jsonify({"error": f"Page {page_num} not found"}), 404

    page_data = page.get("data", {})
    content = json.dumps(page_data, indent=2)
    buf = io.BytesIO(content.encode("utf-8"))
    buf.seek(0)
    filename = f"{invoice_id}_page_{page_num}.json"
    return send_file(buf, as_attachment=True, download_name=filename, mimetype="application/json")


@invoice_routes.route("/download/<invoice_id>/json-pages")
def download_all_pages_json(invoice_id):
    """Download a ZIP file with separate JSON for each page."""
    from bson.objectid import ObjectId
    invoice = collection.find_one({"_id": ObjectId(invoice_id)})
    if not invoice:
        return jsonify({"error": "Invoice not found"}), 404

    data = invoice.get("data", {})
    pages = data.get("pages", []) if isinstance(data, dict) else []

    if not pages:
        return jsonify({"error": "No pages found"}), 404

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for page in pages:
            page_num = page.get("page", 0)
            page_data = page.get("data", {})
            content = json.dumps(page_data, indent=2)
            zf.writestr(f"page_{page_num}.json", content)

    buf.seek(0)
    filename = f"{invoice_id}_all_pages.zip"
    return send_file(buf, as_attachment=True, download_name=filename, mimetype="application/zip")