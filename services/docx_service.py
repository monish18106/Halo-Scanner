import os
import fitz  # PyMuPDF


def _pdf_to_images(pdf_path, base_path):
    """Convert a PDF file to PNG images using PyMuPDF."""
    doc = fitz.open(pdf_path)
    paths = []
    for i in range(len(doc)):
        page = doc[i]
        pix = page.get_pixmap(dpi=200)
        path = f"{base_path}_page_{i}.png"
        pix.save(path)
        paths.append(path)
    doc.close()
    return paths


def convert_docx_to_images(docx_path):
    """Convert DOCX/DOC to images by first converting to PDF via reportlab, then to images."""
    from docx import Document
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors

    doc = Document(docx_path)
    pdf_path = docx_path.rsplit(".", 1)[0] + "_converted.pdf"

    styles = getSampleStyleSheet()
    story = []

    for para in doc.paragraphs:
        if para.text.strip():
            story.append(Paragraph(para.text, styles["Normal"]))
            story.append(Spacer(1, 6))

    for table in doc.tables:
        data = []
        for row in table.rows:
            row_data = [cell.text for cell in row.cells]
            data.append(row_data)
        if data:
            t = Table(data)
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]))
            story.append(t)
            story.append(Spacer(1, 12))

    if not story:
        story.append(Paragraph("Empty document", styles["Normal"]))

    pdf_doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    pdf_doc.build(story)

    paths = _pdf_to_images(pdf_path, docx_path)
    os.remove(pdf_path)
    return paths


def convert_excel_to_images(excel_path):
    """Convert Excel to images by rendering sheets to PDF then to images."""
    import openpyxl
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors

    wb = openpyxl.load_workbook(excel_path, data_only=True)
    pdf_path = excel_path.rsplit(".", 1)[0] + "_converted.pdf"

    styles = getSampleStyleSheet()
    story = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        story.append(Paragraph(f"Sheet: {sheet_name}", styles["Heading2"]))

        data = []
        for row in ws.iter_rows(values_only=True):
            row_data = [str(cell) if cell is not None else "" for cell in row]
            data.append(row_data)

        if data:
            t = Table(data)
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ]))
            story.append(t)
        story.append(Spacer(1, 20))

    if not story:
        story.append(Paragraph("Empty workbook", styles["Normal"]))

    pdf_doc = SimpleDocTemplate(pdf_path, pagesize=landscape(A4))
    pdf_doc.build(story)

    paths = _pdf_to_images(pdf_path, excel_path)
    os.remove(pdf_path)
    return paths

    os.remove(pdf_path)
    return paths
