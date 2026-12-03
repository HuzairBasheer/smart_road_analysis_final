"""
Overall risk verdict for a fully-analyzed video — mirrors road_risk.py's
structure (score/level/factors/suggestions) so video analysis reads as a real
assessment.

Rule-based on purpose: these are real collected event counts + congestion
data from the video, combined with clear, explainable thresholds - not a
trained model, and that's fine to say plainly in your report.
"""

def analyze_video_risk(max_vehicles, triple_count, wrongway_count, ambulance_count,
                        congestion_levels, duration_sec):
    factors = []
    score = 0

    # --- Congestion ---
    total = len(congestion_levels) or 1
    high_pct = congestion_levels.count("High") / total * 100
    if high_pct > 50:
        score += 30
        factors.append(f"Heavy congestion for {high_pct:.0f}% of the footage")
    elif high_pct > 20:
        score += 15
        factors.append(f"Moderate-to-heavy congestion for {high_pct:.0f}% of the footage")

    # --- Violations, scaled to footage length so a 5s clip isn't judged like a 5min one ---
    minutes = max(duration_sec / 60, 0.1)
    triple_rate = triple_count / minutes
    wrongway_rate = wrongway_count / minutes

    if triple_rate >= 2:
        score += 30
        factors.append(f"Frequent triple-riding — {triple_count} incident(s) in {minutes:.1f} min")
    elif triple_count > 0:
        score += 15
        factors.append(f"{triple_count} triple-riding incident(s) detected")

    if wrongway_rate >= 1:
        score += 25
        factors.append(f"Frequent wrong-way driving — {wrongway_count} vehicle(s) in {minutes:.1f} min")
    elif wrongway_count > 0:
        score += 12
        factors.append(f"{wrongway_count} wrong-way vehicle(s) detected")

    if ambulance_count > 0:
        factors.append(f"{ambulance_count} ambulance(s) identified — verify right-of-way was given")

    score = min(score, 100)
    if score >= 55:
        level = "High"
    elif score >= 25:
        level = "Moderate"
    else:
        level = "Low"

    suggestions = []
    if high_pct > 20:
        suggestions.append("Consider traffic signal re-timing or an additional lane/diversion at peak load")
    if triple_count > 0:
        suggestions.append("Increase enforcement presence for triple-riding at this location")
    if wrongway_count > 0:
        suggestions.append("Install physical median barrier or wrong-way spike strips")
    if not suggestions:
        suggestions.append("No major violation pattern detected in this clip")

    return {
        "risk_score": score,
        "risk_level": level,
        "factors": factors,
        "suggestions": suggestions,
        "duration_sec": round(duration_sec, 1),
        "high_congestion_pct": round(high_pct, 1),
    }
