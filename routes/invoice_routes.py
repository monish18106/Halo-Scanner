from flask import Blueprint,request,jsonify

from services.file_service import save_file
from services.pdf_service import convert_pdf_to_images
from services.preprocess_service import preprocess_image
from services.ocr_service import extract_text
from services.llm_service import extract_invoice_data
from models.invoice import save_invoice

invoice_routes=Blueprint("invoice_routes",__name__)

@invoice_routes.route("/upload",methods=["POST"])
def upload_invoice():

    file=request.files["file"]

    filepath=save_file(file)

    images=[filepath]

    if filepath.endswith(".pdf"):

        images=convert_pdf_to_images(filepath)

    full_text=""

    for img in images:

        processed=preprocess_image(img)

        text=extract_text(processed)

        full_text+=text+"\n"

    data=extract_invoice_data(full_text)

    invoice_id=save_invoice({"data":data})

    return jsonify({
        "invoice_id":invoice_id,
        "data":data
    })