from services.ocr_service import extract_text
from services.llm_service import extract_invoice_data

image_path = "uploads/WhatsApp Image 2026-03-12 at 4.18.24 PM.png"

print("\nRunning OCR...\n")

text = extract_text(image_path)

print("OCR TEXT:\n")
print(text)

print("\nRunning LLM extraction...\n")

data = extract_invoice_data(text)

print("LLM OUTPUT:\n")
print(data)