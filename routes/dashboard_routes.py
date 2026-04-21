from flask import Blueprint, render_template
from models.invoice import collection
from bson.objectid import ObjectId

dashboard_routes = Blueprint("dashboard_routes", __name__)


def _extract_display_fields(inv):
    """Extract flat display fields from either old or new data structure."""
    data = inv.get("data", {})
    if not isinstance(data, dict):
        return {}

    # New format: fields are inside pages[0].data
    pages = data.get("pages", [])
    if pages and isinstance(pages, list):
        # Combine from all pages, first non-null wins
        flat = {}
        for page in pages:
            page_data = page.get("data", {})
            if not isinstance(page_data, dict):
                continue
            for key in ("invoice_number", "invoice_date", "vendor_name", "total_amount"):
                if not flat.get(key) and page_data.get(key):
                    flat[key] = page_data[key]
        flat["source_file"] = data.get("source_file", "")
        return flat

    # Old format: fields directly in data
    return data


def _build_invoice_list(invoices):
    """Attach display fields and return the list."""
    for inv in invoices:
        inv["display"] = _extract_display_fields(inv)
    return invoices


def _deduplicate(invoices):
    """Remove duplicate invoices based on invoice_number + vendor_name."""
    seen = set()
    unique = []
    for inv in invoices:
        d = inv["display"]
        inv_num = d.get("invoice_number") or ""
        vendor = d.get("vendor_name") or ""
        key = (inv_num.strip().lower(), vendor.strip().lower())
        # Always keep entries with no invoice number (they are unique unknowns)
        if key == ("", ""):
            unique.append(inv)
        elif key not in seen:
            seen.add(key)
            unique.append(inv)
    return unique


@dashboard_routes.route("/dashboard")
def dashboard():
    invoices = _build_invoice_list(list(collection.find().sort("_id", -1)))
    invoices = _deduplicate(invoices)
    # Show only latest 5 on dashboard
    return render_template("dashboard.html", invoices=invoices[:5])


@dashboard_routes.route("/dashboard/history")
def history():
    invoices = _build_invoice_list(list(collection.find().sort("_id", -1)))
    return render_template("history.html", invoices=invoices)


@dashboard_routes.route("/invoice/<id>")
def view_invoice(id):
    invoice = collection.find_one({"_id": ObjectId(id)})
    if not invoice:
        return "Invoice not found", 404

    data = invoice.get("data", {})
    pages = data.get("pages", []) if isinstance(data, dict) else []

    # Build flat combined data from all pages
    flat = {}
    all_items = []
    for page in pages:
        page_data = page.get("data", {})
        if not isinstance(page_data, dict):
            continue
        for key, val in page_data.items():
            if key == "items" and isinstance(val, list):
                all_items.extend(val)
            elif val is not None and not flat.get(key):
                flat[key] = val
    if all_items:
        flat["items"] = all_items

    invoice["flat"] = flat
    invoice["pages"] = pages
    invoice["gstin_summary"] = data.get("gstin_summary", {}) if isinstance(data, dict) else {}
    invoice["source_file"] = data.get("source_file", "") if isinstance(data, dict) else ""
    invoice["total_pages"] = data.get("total_pages", len(pages)) if isinstance(data, dict) else 0

    return render_template("invoice_view.html", invoice=invoice)