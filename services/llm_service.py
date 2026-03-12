from groq import Groq
from config import Config

client = Groq(api_key=Config.GROQ_API_KEY)

def extract_invoice_data(ocr_text):

    prompt = f"""
Extract invoice information from the text.

Return ONLY JSON with:

invoice_number
invoice_date
vendor_name
vendor_gstin
buyer_gstin
subtotal
cgst
sgst
igst
total_amount

Text:
{ocr_text}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    return response.choices[0].message.content