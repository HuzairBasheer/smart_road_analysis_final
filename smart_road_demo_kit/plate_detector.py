# plate_detector.py
import cv2
import numpy as np
import os
from pathlib import Path
from collections import Counter
from ultralytics import YOLO

try:
    import easyocr

    reader = easyocr.Reader(["en"], gpu=True)
    print("[OCR] EasyOCR loaded successfully with GPU!")
except Exception as e:
    print(f"[OCR] EasyOCR failed to load: {e}")
    reader = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

_default_plate_weights = Path(__file__).parent / "weights" / "plate_best.pt"
_legacy_plate_weights = Path.home() / "Documents" / "runs" / "detect" / "train-3" / "weights" / "best.pt"
_plate_weights = Path(os.environ.get("PLATE_MODEL_PATH", _default_plate_weights))
if not _plate_weights.is_file():
    _plate_weights = _legacy_plate_weights
if not _plate_weights.is_file():
    raise FileNotFoundError(
        f"Plate model weights not found. Copy best.pt to {_default_plate_weights} "
        "or set PLATE_MODEL_PATH."
    )
plate_model = YOLO(str(_plate_weights))


def get_iou(box1, box2):
    xi1 = max(box1[0], box2[0])
    yi1 = max(box1[1], box2[1])
    xi2 = min(box1[2], box2[2])
    yi2 = min(box1[3], box2[3])
    inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)
    box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
    box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union_area = box1_area + box2_area - inter_area
    return inter_area / union_area if union_area else 0


def preprocess_plate_crop(crop_bgr):
    """Upscale + CLAHE contrast (handles glare/shadow far better than a flat
    equalize) before OCR ever sees it."""
    h, w = crop_bgr.shape[:2]
    scale = max(2, 220 // max(h, 1))
    crop = cv2.resize(crop_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 9, 75, 75)
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    return gray


def read_plate_text(plate_crop):
    """Reads ALL text fragments in the crop (not just result[0]) and joins
    them left-to-right - fixes plates that OCR splits into multiple words."""
    processed = preprocess_plate_crop(plate_crop)
    text = ""

    if reader:
        try:
            ocr_res = reader.readtext(
                processed, allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            )
            ocr_res = [r for r in ocr_res if r[2] > 0.25]
            ocr_res.sort(key=lambda r: r[0][0][0])
            text = "".join(r[1] for r in ocr_res).upper()
            text = "".join(c for c in text if c.isalnum())
        except Exception:
            pass

    if not text and pytesseract:
        try:
            raw = pytesseract.image_to_string(processed, config="--psm 7")
            text = "".join(c for c in raw if c.isalnum()).upper()
        except Exception:
            pass

    return text


class PlateVoter:
    """Accumulates plate reads per tracked vehicle across the whole video and
    returns the most-agreed-upon text instead of trusting one frame's read."""

    def __init__(self):
        self.votes = {}  # track_id -> Counter(text -> count)

    def add(self, track_id, text):
        if not text or len(text) < 4:
            return
        self.votes.setdefault(track_id, Counter())[text] += 1

    def best(self, track_id):
        c = self.votes.get(track_id)
        if not c:
            return None
        return max(c.items(), key=lambda kv: (kv[1], len(kv[0])))[0]

    def final_plates(self):
        return {tid: self.best(tid) for tid in self.votes if self.best(tid)}


def detect_plates(frame, vehicle_boxes=None, vehicle_ids=None, voter=None):
    """Runs plate detection per vehicle box only (no redundant full-frame
    pass) when vehicle_boxes are given; falls back to a full-frame pass only
    if none were provided at all."""
    device = "0" if plate_model.device.type == "cuda" else "cpu"
    h, w = frame.shape[:2]
    raw_detections = []  # (box, conf, vehicle_id)

    if vehicle_boxes:
        for i, v_box in enumerate(vehicle_boxes):
            vx1, vy1, vx2, vy2 = map(int, v_box)
            crop = frame[vy1:vy2, vx1:vx2]
            if crop.size == 0:
                continue
            vid = vehicle_ids[i] if vehicle_ids and i < len(vehicle_ids) else None
            crop_results = plate_model(crop, conf=0.15, verbose=False, device=device)
            for box in crop_results[0].boxes:
                px1, py1, px2, py2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                abs_box = [px1 + vx1, py1 + vy1, px2 + vx1, py2 + vy1]
                raw_detections.append((abs_box, conf, vid))
    else:
        full_results = plate_model(frame, conf=0.15, verbose=False, device=device)
        for box in full_results[0].boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            raw_detections.append(([x1, y1, x2, y2], float(box.conf[0]), None))

    # NMS across all collected detections
    raw_detections = sorted(raw_detections, key=lambda x: x[1], reverse=True)
    final = []
    for box, conf, vid in raw_detections:
        keep = True
        for accepted_box, _ in final:
            if get_iou(box, accepted_box) > 0.4:
                keep = False
                break
        if keep:
            final.append((box, vid))

    plates_found = []
    for box, vid in final:
        bx1, by1, bx2, by2 = box
        ph, pw = by2 - by1, bx2 - bx1
        pad_y, pad_x = int(ph * 0.15), int(pw * 0.15)
        y1_pad, y2_pad = max(0, by1 - pad_y), min(h, by2 + pad_y)
        x1_pad, x2_pad = max(0, bx1 - pad_x), min(w, bx2 + pad_x)
        plate_crop = frame[y1_pad:y2_pad, x1_pad:x2_pad]
        if plate_crop.size == 0:
            continue

        text = read_plate_text(plate_crop)
        if not text or len(text) < 4:
            continue  # drop unreadable plates instead of faking "PLATE"

        if voter is not None and vid is not None:
            voter.add(vid, text)

        plates_found.append({"box": box, "text": text, "vehicle_id": vid})

    return plates_found
