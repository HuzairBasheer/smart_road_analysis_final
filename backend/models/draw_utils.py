"""
Draws detection results directly onto frames: vehicle/person boxes, triple-riding
alerts, plate text, ambulance flags, wrong-way flags, helmet status. This is what
turns the pipeline from "a table of numbers" into a visibly working CV system.

CHANGES from previous version:
- Border thickness reduced (1px for normal detections, 2px for alerts - was 2/3)
- Labels are now colored text with a thin black outline stroke for legibility,
  instead of a filled solid-color background box behind white text. This reads
  as far less "debug overlay" and far more like a real product HUD.
"""
import cv2

COLORS = {
    "car": (255, 180, 60),
    "motorcycle": (60, 200, 255),
    "bus": (255, 120, 200),
    "truck": (180, 120, 255),
    "person": (120, 255, 120),
    "triple_riding": (0, 0, 255),
    "wrong_way": (0, 140, 255),
    "ambulance": (0, 255, 255),
    "plate": (255, 255, 255),
    "no_helmet": (0, 0, 255),
    "helmet": (0, 255, 0),
}


def _outlined_text(frame, text, org, color, font_scale=0.5, thickness=1):
    """Draws text with a thin black outline behind it so colored text stays
    legible over any background, without needing a filled box."""
    x, y = org
    # outline pass (black, slightly thicker, drawn in a small ring around the text)
    for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
        cv2.putText(frame, text, (x + dx, y + dy), cv2.FONT_HERSHEY_SIMPLEX,
                    font_scale, (0, 0, 0), thickness, cv2.LINE_AA)
    # colored pass on top
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX,
                font_scale, color, thickness, cv2.LINE_AA)
    return frame


def _box(frame, box, color, label=None, thickness=1):
    x1, y1, x2, y2 = [int(v) for v in box]
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
    if label:
        # label sits just above the box; colored text + outline, no filled bg
        text_y = max(14, y1 - 6)
        _outlined_text(frame, label, (x1, text_y), color, font_scale=0.5, thickness=1)
    return frame


def annotate_frame(frame, detections, triple_riding_boxes=None, plates=None,
                    ambulance_boxes=None, wrong_way_centroids=None, helmet_results=None,
                    frame_idx=None, congestion_level=None):
    """
    detections: list of {"cls": str, "box": [x1,y1,x2,y2], "conf": float}
    triple_riding_boxes: list of motorcycle boxes flagged for triple riding
    plates: list of {"box": [...], "text": str}
    ambulance_boxes: list of vehicle boxes flagged as ambulance
    wrong_way_centroids: list of (x, y) points flagged wrong-way
    helmet_results: list of {"box": [...], "class": "helmet"/"no-helmet"}
    """
    out = frame.copy()
    triple_riding_boxes = triple_riding_boxes or []
    plates = plates or []
    ambulance_boxes = ambulance_boxes or []
    wrong_way_centroids = wrong_way_centroids or []
    helmet_results = helmet_results or []

    for det in detections:
        cls, box = det["cls"], det["box"]
        if cls == "person":
            continue  # skip drawing every pedestrian box - keeps the frame readable
        color = COLORS.get(cls, (200, 200, 200))
        _box(out, box, color, cls, thickness=1)

    for tb in triple_riding_boxes:
        _box(out, tb, COLORS["triple_riding"], "TRIPLE RIDING", thickness=2)

    for p in plates:
        _box(out, p["box"], COLORS["plate"], p["text"], thickness=1)

    for ab in ambulance_boxes:
        _box(out, ab, COLORS["ambulance"], "AMBULANCE", thickness=2)

    for h in helmet_results:
        is_violation = any(
            k in h["class"].lower()
            for k in ("without", "no-helmet", "no_helmet", "no helmet")
        )
        color = COLORS["no_helmet"] if is_violation else COLORS["helmet"]
        _box(out, h["box"], color, h["class"].upper(), thickness=1)

    for cx, cy in wrong_way_centroids:
        cv2.circle(out, (int(cx), int(cy)), 14, COLORS["wrong_way"], 2)
        _outlined_text(out, "WRONG WAY", (int(cx) - 40, int(cy) - 20),
                       COLORS["wrong_way"], font_scale=0.5, thickness=1)

    # HUD overlay - kept minimal, top-left, outlined white text
    hud_lines = []
    if frame_idx is not None:
        hud_lines.append(f"Frame {frame_idx}")
    if congestion_level is not None:
        hud_lines.append(f"Congestion: {congestion_level}")
    for i, line in enumerate(hud_lines):
        _outlined_text(out, line, (10, 24 + i * 22), (255, 255, 255), font_scale=0.55, thickness=1)

    return out
