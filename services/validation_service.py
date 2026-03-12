import re

def validate_gstin(gstin):

    pattern=r"\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}"

    return bool(re.match(pattern,gstin))


def validate_tax(subtotal,cgst,sgst,igst,total):

    tax=cgst+sgst+igst

    return subtotal+tax==total