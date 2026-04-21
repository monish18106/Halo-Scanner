import json
import os
from config import Config
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch


def ensure_export_folder():
    os.makedirs(Config.EXPORT_FOLDER, exist_ok=True)


def export_json(data, filename):
    ensure_export_folder()
    path = os.path.join(Config.EXPORT_FOLDER, f"{filename}.json")
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


def export_pdf(data, filename):
    ensure_export_folder()
    path = os.path.join(Config.EXPORT_FOLDER, f"{filename}.pdf")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title2", parent=styles["Heading1"], fontSize=16, spaceAfter=20)
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=12, spaceAfter=10)
    normal_style = styles["Normal"]

    story = []
    story.append(Paragraph("Invoice Data Extract", title_style))
    story.append(Spacer(1, 12))

    # Main fields
    main_fields = [
        ("Invoice Number", data.get("invoice_number")),
        ("Invoice Date", data.get("invoice_date")),
        ("Vendor Name", data.get("vendor_name")),
        ("Vendor Address", data.get("vendor_address")),
        ("Vendor GSTIN", data.get("vendor_gstin")),
        ("Buyer Name", data.get("buyer_name")),
        ("Buyer Address", data.get("buyer_address")),
        ("Buyer GSTIN", data.get("buyer_gstin")),
    ]

    for label, value in main_fields:
        if value:
            story.append(Paragraph(f"<b>{label}:</b> {value}", normal_style))
            story.append(Spacer(1, 4))

    # Items table
    items = data.get("items", [])
    if items:
        story.append(Spacer(1, 12))
        story.append(Paragraph("Line Items", heading_style))

        table_data = [["#", "Description", "HSN", "Qty", "Unit Price", "Amount"]]
        for i, item in enumerate(items, 1):
            table_data.append([
                str(i),
                str(item.get("description", "")),
                str(item.get("hsn_code", "") or ""),
                str(item.get("quantity", "") or ""),
                str(item.get("unit_price", "") or ""),
                str(item.get("amount", "") or ""),
            ])

        t = Table(table_data, colWidths=[30, 180, 60, 50, 70, 70])
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#007BFF")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        story.append(t)

    # Totals
    story.append(Spacer(1, 16))
    story.append(Paragraph("Tax & Total", heading_style))
    totals = [
        ("Subtotal", data.get("subtotal")),
        ("CGST", data.get("cgst")),
        ("SGST", data.get("sgst")),
        ("IGST", data.get("igst")),
        ("Total Tax", data.get("total_tax")),
        ("Total Amount", data.get("total_amount")),
    ]
    for label, value in totals:
        if value is not None:
            story.append(Paragraph(f"<b>{label}:</b> {value}", normal_style))
            story.append(Spacer(1, 4))

    # Additional info
    extra = [
        ("Payment Terms", data.get("payment_terms")),
        ("Due Date", data.get("due_date")),
        ("Bank Details", data.get("bank_details")),
    ]
    has_extra = any(v for _, v in extra)
    if has_extra:
        story.append(Spacer(1, 12))
        story.append(Paragraph("Additional Details", heading_style))
        for label, value in extra:
            if value:
                story.append(Paragraph(f"<b>{label}:</b> {value}", normal_style))
                story.append(Spacer(1, 4))

    doc = SimpleDocTemplate(path, pagesize=A4)
    doc.build(story)
    return path