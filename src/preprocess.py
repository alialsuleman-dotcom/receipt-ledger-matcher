import cv2
import numpy as np


def estimate_skew_angle(binary_img: np.ndarray) -> float:
    coords = np.column_stack(np.where(binary_img > 0))
    if len(coords) < 50:
        return 0.0
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    # Ignore tiny jitter angles; rotating by <0.5 deg blurs thin receipt fonts more than it helps.
    return 0.0 if abs(angle) < 0.5 or abs(angle) > 25.0 else float(angle)


def deskew_image(image: np.ndarray, angle: float) -> np.ndarray:
    if angle == 0.0:
        return image
    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    rot_mat = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        image, rot_mat, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )


def preprocess_receipt(image_bgr: np.ndarray) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Empty image passed to preprocess_receipt")

    if len(image_bgr.shape) == 3:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    else:
        gray = image_bgr.copy()

    # Slight blur removes thermal paper grain before thresholding.
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)

    # Using block size 11 here because 15 washed out faint thermal ink on showroom receipts.
    thresh = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,
        4,
    )

    inverted = cv2.bitwise_not(thresh)
    angle = estimate_skew_angle(inverted)
    return deskew_image(thresh, angle)


def is_too_blurry(image_bgr: np.ndarray, min_variance: float = 40.0) -> bool:
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY) if len(image_bgr.shape) == 3 else image_bgr
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    return float(variance) < min_variance
