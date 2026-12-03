"""
Wrong-route (wrong-way driving) detection.
This is a heuristic, not a trained model: it tracks each vehicle's centroid across
frames (simple nearest-centroid tracker - no need for a heavy tracker like DeepSORT
for a project demo) and compares its movement direction against the expected/allowed
direction of travel for that road (set by the user, e.g. picking "left-to-right"
for the sample video).
"""
import numpy as np

EXPECTED_DIRECTIONS = {
    "left_to_right": np.array([1, 0]),
    "right_to_left": np.array([-1, 0]),
    "top_to_bottom": np.array([0, 1]),
    "bottom_to_top": np.array([0, -1]),
}


class SimpleTracker:
    def __init__(self, max_distance=80, max_missed=5):
        self.next_id = 0
        self.tracks = {}
        self.max_distance = max_distance
        self.max_missed = max_missed

    def update(self, boxes, frame_idx=0):  # <-- add frame_idx=0 here
        centroids = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in boxes]
        unmatched = set(range(len(centroids)))
        assigned = {}

        for tid, track in list(self.tracks.items()):
            best_idx, best_dist = None, self.max_distance
            for idx in unmatched:
                d = np.hypot(
                    centroids[idx][0] - track["centroid"][0],
                    centroids[idx][1] - track["centroid"][1],
                )
                if d < best_dist:
                    best_dist, best_idx = d, idx
            if best_idx is not None:
                track["history"].append(track["centroid"])
                track["centroid"] = centroids[best_idx]
                track["missed"] = 0
                assigned[tid] = best_idx
                unmatched.discard(best_idx)
            else:
                track["missed"] += 1

        self.tracks = {
            tid: t for tid, t in self.tracks.items() if t["missed"] <= self.max_missed
        }

        for idx in unmatched:
            self.tracks[self.next_id] = {
                "centroid": centroids[idx],
                "history": [],
                "missed": 0,
                "first_frame": frame_idx,  # <-- needed since track_id lookups assume this exists nowhere else, but harmless to add
            }
            assigned[self.next_id] = idx
            self.next_id += 1

        return assigned


def check_wrong_way(tracker, min_history=4, angle_threshold_deg=110, expected="left_to_right"):
    """
    Inspect all active tracks with enough history and flag ones moving opposite
    to the expected direction.
    Returns list of {track_id, centroid, angle_diff_deg}.
    """
    expected_vec = EXPECTED_DIRECTIONS.get(expected, EXPECTED_DIRECTIONS["left_to_right"])
    flags = []
    for tid, track in tracker.tracks.items():
        hist = track["history"]
        if len(hist) < min_history:
            continue
        start, end = hist[-min_history], track["centroid"]
        move_vec = np.array([end[0] - start[0], end[1] - start[1]])
        norm = np.linalg.norm(move_vec)
        if norm < 5:
            continue
        move_unit = move_vec / norm
        cos_angle = np.clip(np.dot(move_unit, expected_vec), -1, 1)
        angle_diff = np.degrees(np.arccos(cos_angle))
        if angle_diff > angle_threshold_deg:
            flags.append({"track_id": tid, "centroid": track["centroid"], "angle_diff_deg": round(float(angle_diff), 1)})
    return flags
