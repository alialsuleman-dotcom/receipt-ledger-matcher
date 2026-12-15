import cv2

def clean_img(path):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    return cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 4)
