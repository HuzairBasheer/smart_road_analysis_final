"""
Core detection module using pretrained YOLOv8 (COCO weights - no training needed).
Handles: vehicle/person detection, traffic congestion scoring, triple-riding detection.
"""
from ultralytics import YOLO
import numpy as np
import os
from pathlib import Path

# COCO class ids we care about
VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
PERSON_CLASS = 0
MOTORCYCLE_CLASS = 3

_model = None


def get_model(weights=None):
    """Lazy-load the pretrained YOLO model (downloads automatically on first use)."""
    global _model
    if _model is None:
        if weights is None:
            bundled_weights = Path(__file__).parent / "weights" / "yolov8m.pt"
            weights = str(bundled_weights) if bundled_weights.is_file() else "yolov8m.pt"
        weights = os.environ.get("VEHICLE_MODEL_PATH", weights)
        _model = YOLO(weights)
    return _model


def box_center(box):
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def box_distance(b1, b2):
    c1, c2 = box_center(b1), box_center(b2)
    return np.hypot(c1[0] - c2[0], c1[1] - c2[1])


def analyze_frame(frame, model=None, congestion_thresholds=(6, 12)):
    """
    Run detection on a single frame.
    Returns a dict with vehicle counts, congestion level, and triple-riding flags.
    """
    model = model or get_model()
    results = model(frame, verbose=False)[0]

    persons, motorcycles, vehicle_counts = [], [], {v: 0 for v in VEHICLE_CLASSES.values()}
    boxes_out = []

    for box in results.boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])
        xyxy = box.xyxy[0].tolist()

        if cls_id == PERSON_CLASS:
            persons.append(xyxy)
            boxes_out.append({"cls": "person", "box": xyxy, "conf": conf})
        elif cls_id in VEHICLE_CLASSES:
            name = VEHICLE_CLASSES[cls_id]
            vehicle_counts[name] += 1
            boxes_out.append({"cls": name, "box": xyxy, "conf": conf})
            if cls_id == MOTORCYCLE_CLASS:
                motorcycles.append(xyxy)

    # --- Triple riding logic ---
    # For each motorcycle, count persons whose box-center lies within a proximity
    # radius scaled to the motorcycle's own box size (near/overlapping it).
    def iou(a, b):
        ax1, ay1, ax2, ay2 = a
        bx1, by1, bx2, by2 = b
        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
        inter = iw * ih
        area_a = (ax2 - ax1) * (ay2 - ay1)
        area_b = (bx2 - bx1) * (by2 - by1)
        union = area_a + area_b - inter
        return inter / union if union > 0 else 0

    triple_riding_flags = []
    for m_box in motorcycles:
        riders = sum(1 for p_box in persons if iou(m_box, p_box) > 0.12)
        if riders >= 3:
            triple_riding_flags.append({"motorcycle_box": m_box, "rider_count": riders})

    # --- Congestion scoring ---
    total_vehicles = sum(vehicle_counts.values())
    low_t, high_t = congestion_thresholds
    if total_vehicles < low_t:
        congestion_level = "Low"
    elif total_vehicles < high_t:
        congestion_level = "Moderate"
    else:
        congestion_level = "High"

    return {
        "vehicle_counts": vehicle_counts,
        "total_vehicles": total_vehicles,
        "person_count": len(persons),
        "congestion_level": congestion_level,
        "triple_riding_flags": triple_riding_flags,
        "boxes": boxes_out,
    }
