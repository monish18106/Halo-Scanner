from paddleocr import PaddleOCR

ocr = PaddleOCR(lang="en")

def extract_text(image_path):

    result = ocr.ocr(image_path)

    text = []

    for line in result:
        for word in line:
            text.append(word[1][0])

    return " ".join(text)