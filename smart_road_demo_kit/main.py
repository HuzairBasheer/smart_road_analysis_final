from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Depends, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sys, os, cv2, tempfile, torch, json, time
import numpy as np

sys.path.append(os.path.join(os.path.dirname(__file__), "models"))
from road_risk import analyze_road_image
from vehicle_detector import analyze_frame, get_model
from plate_detector import detect_plates
from ambulance_detector import check_ambulance
from wrong_route import SimpleTracker, check_wrong_way
from draw_utils import annotate_frame
from helmet_detector import detect_helmets, crop_head_region
from database import init_db, create_user, verify_user, save_upload, get_history
from auth import create_token, verify_token
from plate_detector import detect_plates, PlateVoter
from helmet_detector import detect_helmets, HelmetVoter

tracker = SimpleTracker()
plate_voter = PlateVoter()
helmet_voter = HelmetVoter()
frame_idx = 0
app = FastAPI()
init_db()


class AuthRequest(BaseModel):
    username: str
    password: str


def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    payload = verify_token(authorization.split(" ")[1])
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload


@app.post("/register")
def register(req: AuthRequest):
    ok = create_user(req.username, req.password)
    if not ok:
        raise HTTPException(status_code=400, detail="Username already exists")
    return {"status": "registered"}


@app.post("/login")
def login(req: AuthRequest):
    user_id = verify_user(req.username, req.password)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_token(user_id, req.username)
    return {"token": token, "username": req.username}


@app.get("/history")
def history(user=Depends(get_current_user)):
    return {"uploads": get_history(user["user_id"])}


device_target = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[Initialization] Loading YOLO weights onto: {device_target.upper()}")
model = get_model()
if hasattr(model, "to"):
    model.to(device_target)


@app.get("/ping")
def ping():
    return {"status": "ok"}


@app.post("/analyze-road-image")
async def analyze_road(file: UploadFile = File(...), user=Depends(get_current_user)):
    contents = await file.read()
    img_array = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    result = analyze_road_image(image)
    upload_id = save_upload(user["user_id"], "road_image", file.filename, json.dumps(result))
    result["upload_id"] = upload_id
    return result


@app.post("/analyze-video")
async def analyze_video(
    file: UploadFile = File(...),
    direction: str = Form("left_to_right"),
    enable_helmet: bool = Form(False),
    enable_plate: bool = Form(True),
    enable_ambulance: bool = Form(True),
    enable_wrongway: bool = Form(True),
    enable_triple: bool = Form(True),
    user=Depends(get_current_user),
):
    contents = await file.read()
    tmp_in = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    tmp_in.write(contents)
    tmp_in.close()

    cap = cv2.VideoCapture(tmp_in.name)
    native_fps = cap.get(cv2.CAP_PROP_FPS)
    if native_fps <= 0 or np.isnan(native_fps):
        native_fps = 24.0

    frame_skip = 6  

    os.makedirs("outputs", exist_ok=True)
    tmp_upload_id = int(time.time() * 1000)  # temp unique name until we get the real DB id
    out_path = f"outputs/annotated_{tmp_upload_id}.mp4"
    writer = None

    tracker = SimpleTracker()
    frame_idx = 0
    triple_events = []
    plate_reads = set()
    amb_events = []
    wrong_events = []
    flagged_wrong_way_ids = set()
    max_vehicles = 0

    last_res_boxes = []
    last_triple_boxes = []
    last_fplates = []
    last_amb_boxes = []
    last_wflags = []
    last_helmets = []
    last_congestion = "Low"

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        h0, w0 = frame.shape[:2]
        if w0 > 1280:
            scale = 1280 / w0
            frame = cv2.resize(frame, (1280, int(h0 * scale)))

        if writer is None:
            fh, fw = frame.shape[:2]
            # FIX: writer fps must match native_fps since every frame is written below
            # (was native_fps/frame_skip - caused the slow-motion output bug)
            writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), native_fps, (fw, fh))

        if frame_idx % frame_skip == 0:
            res = analyze_frame(frame, model=model)
            max_vehicles = max(max_vehicles, res["total_vehicles"])

            vboxes = [b["box"] for b in res["boxes"] if b["cls"] != "person"]
            assigned = tracker.update(
                vboxes, frame_idx
            )  # {track_id: index_into_vboxes}
            box_to_track_id = {idx: tid for tid, idx in assigned.items()}

            last_res_boxes = res["boxes"]
            last_congestion = res["congestion_level"]

            run_api_calls_this_frame = (frame_idx // frame_skip) % 3 == 0

            # non_person_boxes must be built in the SAME order as vboxes above,
            # since box_to_track_id's indices are positions into that list
            non_person_boxes = [b for b in res["boxes"] if b["cls"] != "person"]

            motorcycles_with_ids = []
            for i, b in enumerate(non_person_boxes):
                if b["cls"] == "motorcycle":
                    tid = box_to_track_id.get(i)
                    motorcycles_with_ids.append((b["box"], tid))

            if enable_helmet and run_api_calls_this_frame:
                last_helmets = []
                for m_box, tid in motorcycles_with_ids:
                    crop, offset = crop_head_region(frame, m_box)
                    if crop.size > 0:
                        try:
                            helmet_predictions = detect_helmets(
                                crop, confidence=15, track_id=tid, voter=helmet_voter
                            )
                            for hp in helmet_predictions:
                                hx1, hy1, hx2, hy2 = hp["box"]
                                last_helmets.append(
                                    {
                                        "box": [
                                            hx1 + offset[0],
                                            hy1 + offset[1],
                                            hx2 + offset[0],
                                            hy2 + offset[1],
                                        ],
                                        "class": hp["class"],
                                    }
                                )
                        except Exception as e:
                            print(f"[helmet] error: {e}")
            if enable_triple:
                triple_flags = res["triple_riding_flags"]
                last_triple_boxes = [f["motorcycle_box"] for f in triple_flags]
                for f in triple_flags:
                    triple_events.append(
                        {"frame": frame_idx, "riders": f["rider_count"]}
                    )
            else:
                last_triple_boxes = []

            if run_api_calls_this_frame and (enable_plate or enable_ambulance):
                last_fplates, last_amb_boxes = [], []
                vehicles_to_check = []
                vehicle_ids_to_check = []
                for i, b in enumerate(non_person_boxes):
                    if b["cls"] in ("car", "bus", "truck", "motorcycle"):
                        vehicles_to_check.append(b["box"])
                        vehicle_ids_to_check.append(box_to_track_id.get(i))
                        if enable_ambulance:
                            x1, y1, x2, y2 = b["box"]
                            if (x2 - x1) > 80 and (y2 - y1) > 80:
                                try:
                                    is_amb, kw = check_ambulance(frame, b["box"])
                                    if is_amb:
                                        last_amb_boxes.append(b["box"])
                                        amb_events.append(
                                            {"frame": frame_idx, "matched": kw}
                                        )
                                except Exception:
                                    pass
                if enable_plate and vehicles_to_check:
                    try:
                        plates = detect_plates(
                            frame,
                            vehicle_boxes=vehicles_to_check,
                            vehicle_ids=vehicle_ids_to_check,
                            voter=plate_voter,
                        )
                        if plates:
                            last_fplates.extend(plates)
                    except Exception as e:
                        print(f"[plate] error: {e}")

            if enable_wrongway:
                last_wflags = check_wrong_way(tracker, expected=direction)
                for wf in last_wflags:
                    if wf["track_id"] not in flagged_wrong_way_ids:
                        flagged_wrong_way_ids.add(wf["track_id"])
                        wrong_events.append(
                            {"frame": frame_idx, "track_id": wf["track_id"]}
                        )
            else:
                last_wflags = []

        annotated = annotate_frame(
            frame, detections=last_res_boxes, triple_riding_boxes=last_triple_boxes,
            plates=last_fplates, ambulance_boxes=last_amb_boxes,
            wrong_way_centroids=[wf["centroid"] for wf in last_wflags],
            helmet_results=last_helmets, frame_idx=frame_idx, congestion_level=last_congestion,
        )
        writer.write(annotated)
        frame_idx += 1

    cap.release()
    if writer:
        writer.release()
    try:
        os.unlink(tmp_in.name)
    except Exception:
        pass

    final_plates = plate_voter.final_plates()  # {track_id: best_text}
    final_helmets = {tid: helmet_voter.final_class(tid) for tid in helmet_voter.votes}
    final_helmets = {k: v for k, v in final_helmets.items() if v is not None}

    result = {
        "max_vehicles": max_vehicles,
        "triple_riding_events": triple_events,
        "plates": list(
            final_plates.values()
        ),  # one voted read per vehicle, not per frame
        "plates_by_vehicle": final_plates,  # track_id -> plate text
        "helmet_status_by_vehicle": final_helmets,  # track_id -> "helmet"/"no-helmet", voted
        "no_helmet_count": sum(1 for v in final_helmets.values() if v == "no-helmet"),
        "ambulance_events": amb_events,
        "wrong_way_events": wrong_events,
    }
    upload_id = save_upload(user["user_id"], "video", file.filename, json.dumps(result))
    final_path = f"outputs/annotated_{upload_id}.mp4"
    os.replace(out_path, final_path)
    result["upload_id"] = upload_id
    return result

@app.get("/download-annotated-video/{upload_id}")
def download_video(upload_id: int):
    path = f"outputs/annotated_{upload_id}.mp4"
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path, media_type="video/mp4", filename=f"annotated_{upload_id}.mp4")
