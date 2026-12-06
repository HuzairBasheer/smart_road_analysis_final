# helmet_detector.py
import cv2
import os
from pathlib import Path
from ultralytics import YOLO

_default_helmet_weights = Path(__file__).parent / "weights" / "helmet.pt"
_legacy_helmet_weights = Path.home() / "Documents" / "helmet.pt"
_helmet_weights = Path(os.environ.get("HELMET_MODEL_PATH", _default_helmet_weights))
if not _helmet_weights.is_file():
    _helmet_weights = _legacy_helmet_weights
if not _helmet_weights.is_file():
    raise FileNotFoundError(
        f"Helmet model weights not found. Copy helmet.pt to {_default_helmet_weights} "
        "or set HELMET_MODEL_PATH."
    )
model = YOLO(str(_helmet_weights))
print(f"\n[HELMET MODEL] Loaded. Your model's trained classes are: {model.names}\n")


def crop_head_region(frame, motorcycle_box):
    h, w = frame.shape[:2]
    mx1, my1, mx2, my2 = map(int, motorcycle_box)
    box_w, box_h = mx2 - mx1, my2 - my1
    crop_y1 = max(0, my1 - int(box_h * 0.35))
    crop_y2 = min(h, my1 + int(box_h * 0.45))
    crop_x1 = max(0, mx1 - int(box_w * 0.20))
    crop_x2 = min(w, mx2 + int(box_w * 0.20))
    crop = frame[crop_y1:crop_y2, crop_x1:crop_x2]
    offset = (crop_x1, crop_y1)
    return crop, offset


def _enhance(crop):
    """CLAHE contrast boost - helmets often get missed in harsh sun/shadow;
    a weak model benefits from this more than a strong one does."""
    if crop.size == 0:
        return crop
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)


def detect_helmets_raw(crop, confidence=0.15, use_tta=False):
    if crop.size == 0:
        return []
    device = "0" if model.device.type == "cuda" else "cpu"
    crop = _enhance(crop)

    variants = [crop]
    if use_tta:
        variants.append(cv2.flip(crop, 1))

    all_preds = []
    for i, img in enumerate(variants):
        results = model(img, conf=confidence, verbose=False, device=device)
        w = img.shape[1]
        for box in results[0].boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            if i == 1:
                x1, x2 = w - x2, w - x1
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            all_preds.append(
                {"box": [x1, y1, x2, y2], "class": model.names[cls], "confidence": conf}
            )

    if not all_preds:
        return []
    # Only trust the single most confident detection for this crop -
    # a head crop should have exactly one head, so competing boxes are
    # noise, not separate findings.
    best = max(all_preds, key=lambda p: p["confidence"])
    return [best]


def _is_no_helmet(class_name):
    """Matches against 'without', 'no-helmet', 'no_helmet', 'no helmet' -
    covers however a given model's classes happen to be named, instead of
    assuming a specific string always contains the literal substring 'no'."""
    name = class_name.lower()
    return any(k in name for k in ("without", "no-helmet", "no_helmet", "no helmet"))


class HelmetVoter:
    def __init__(self):
        self.votes = {}

    def add(self, track_id, class_name):
        d = self.votes.setdefault(track_id, {"helmet": 0, "no-helmet": 0})
        key = "no-helmet" if _is_no_helmet(class_name) else "helmet"
        d[key] += 1

    def final_class(self, track_id, min_votes=5):
        d = self.votes.get(track_id, {})
        total = d.get("helmet", 0) + d.get("no-helmet", 0)
        if total < min_votes:
            return None
        return "no-helmet" if d.get("no-helmet", 0) > d.get("helmet", 0) else "helmet"


def detect_helmets(crop, confidence=60, track_id=None, voter=None):
    """Kept your original signature/behavior. If you pass track_id + a shared
    HelmetVoter, every prediction also gets logged for end-of-video voting -
    call voter.final_class(track_id) once the video's done for the real verdict."""
    conf = confidence / 100 if confidence > 1 else confidence
    predictions = detect_helmets_raw(crop, confidence=min(conf, 0.15))
    if voter is not None and track_id is not None:
        for p in predictions:
            voter.add(track_id, p["class"])
    return predictions
