from pdf2image import convert_from_path

def convert_pdf_to_images(pdf_path):

    images = convert_from_path(pdf_path)

    paths = []

    for i,img in enumerate(images):

        path = f"{pdf_path}_page_{i}.png"

        img.save(path,"PNG")

        paths.append(path)

    return paths