"""
Road safety risk analysis for a single uploaded road image.

IMPORTANT (be upfront about this in your report/demo): this module is intentionally
rule-based, not a trained ML model. There's no ready-made "accident risk" training
dataset/label, so this uses classical computer-vision
signals (line/edge geometry) to produce a defensible, explainable risk score - which
is actually a legitimate and common approach in road-safety engineering literature
(sight-distance and curvature heuristics), not just a shortcut.

Signals used:
  1. Road curvature - via Hough line angle spread (blind turns bend sharply)
  2. Junction likelihood - via count/density of intersecting line segments
  3. Edge density / visual clutter - proxy for reduced sight-distance
"""
import cv2
import numpy as np


def analyze_road_image(image):
    """
    image: BGR numpy array (as read by cv2.imread)
    Returns a dict with risk_score (0-100), risk_level, contributing_factors, suggestions.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray, 50, 150)

    h, w = gray.shape
    edge_density = float(np.sum(edges > 0)) / (h * w)

    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=60, minLineLength=w // 8, maxLineGap=15)

    angles = []
    line_count = 0
    if lines is not None:
        line_count = len(lines)
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            angles.append(angle)

    factors = []
    score = 0

    # --- Curvature signal: wide spread of line angles suggests a bend/curve ---
    if angles:
        angle_std = float(np.std(angles))
    else:
        angle_std = 0
    if angle_std > 35:
        score += 35
        factors.append("Sharp variation in road-edge angles detected (possible blind turn / curve)")
    elif angle_std > 20:
        score += 18
        factors.append("Moderate curvature detected in road alignment")

    # --- Junction signal: many distinct line directions crossing = likely intersection ---
    if line_count > 40:
        score += 30
        factors.append("High density of intersecting lines - likely a junction/crossing area")
    elif line_count > 20:
        score += 15
        factors.append("Some line intersections detected - possible minor junction")

    # --- Visual clutter / sight-distance proxy ---
    if edge_density > 0.15:
        score += 20
        factors.append("High visual clutter in scene - may reduce driver sight-distance")
    elif edge_density > 0.08:
        score += 10
        factors.append("Moderate visual clutter detected")

    score = min(score, 100)

    if score >= 60:
        risk_level = "High"
    elif score >= 30:
        risk_level = "Moderate"
    else:
        risk_level = "Low"

    # --- Suggestions based on which factors triggered ---
    suggestions = []
    if any("curve" in f.lower() or "turn" in f.lower() for f in factors):
        suggestions.append("Install curve/chevron warning boards before the bend")
        suggestions.append("Add convex mirrors at the blind turn for oncoming-traffic visibility")
    if any("junction" in f.lower() for f in factors):
        suggestions.append("Install a speed breaker / rumble strips before the junction")
        suggestions.append("Add junction warning signage and consider a traffic signal if volume is high")
    if any("clutter" in f.lower() or "sight" in f.lower() for f in factors):
        suggestions.append("Clear roadside obstructions (vegetation/hoardings) to improve sight distance")
    if not suggestions:
        suggestions.append("No major risk factors detected - maintain standard signage and lane markings")

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "contributing_factors": factors,
        "suggestions": suggestions,
        "debug": {"edge_density": round(edge_density, 4), "line_count": line_count, "angle_std": round(angle_std, 1)},
    }
