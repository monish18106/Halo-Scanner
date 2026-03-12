import cv2

def preprocess_image(image_path):

    img = cv2.imread(image_path)

    gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)

    thresh = cv2.threshold(gray,150,255,cv2.THRESH_BINARY)[1]

    processed_path = image_path.replace(".png","_processed.png")

    cv2.imwrite(processed_path,thresh)

    return processed_path