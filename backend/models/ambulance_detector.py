"""
Ambulance detection.
Instead of training a dedicated classifier (expensive, needs a labeled dataset),
this looks for the word "AMBULANCE" (often mirror-printed) on vehicles already
localized by the vehicle detector, using OCR. This is a deliberate, defensible
engineering shortcut given the timeline - document it as such in your report.
"""
import cv2
import pytesseract
from ocr_config import ensure_tesseract_configured

ensure_tesseract_configured()

AMBULANCE_KEYWORDS = ["AMBULANCE", "EMERGENCY", "108", "AMBULANC"]  # OCR is imperfect, allow partial matches


def check_ambulance(frame, vehicle_box):
    """
    Given a vehicle's bounding box (car/bus/truck), OCR the crop and check
    for ambulance-identifying text. Returns (is_ambulance: bool, matched_text: str).
    """
    x1, y1, x2, y2 = [int(v) for v in vehicle_box]
    h, w = frame.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        return False, ""

    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

    text = pytesseract.image_to_string(gray).upper()
    # Also check the horizontally-flipped version - ambulances often have
    # mirror-printed text on the front so it reads correctly in rear-view mirrors
    flipped = cv2.flip(gray, 1)
    text_flipped = pytesseract.image_to_string(flipped).upper()

    combined = text + " " + text_flipped
    for kw in AMBULANCE_KEYWORDS:
        if kw in combined:
            return True, kw
    return False, ""
