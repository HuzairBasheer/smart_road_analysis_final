# Smart Traffic Monitoring — Full App (Auth + Database + Analytics)

## Backend setup
1. Install Tesseract (if not already): https://github.com/UB-Mannheim/tesseract/wiki
2. `cd backend` → `pip install -r requirements.txt`
3. Fill in your Roboflow keys in `start_server.bat`
4. Double-click `start_server.bat` to run — a database file `app.db` is created automatically on first run (SQLite, no server install needed)

## Demo away from your development laptop
The Android emulator address `10.0.2.2` does not work on a physical phone. Build a phone APK with the backend address reachable on the demo network:

```powershell
flutter build apk --dart-define=BACKEND_URL=http://192.168.137.1:8000
```

Replace the example IP with the backend host's IP on the same Wi-Fi/hotspot network. The phone and backend host must be on that network, and the host must allow inbound TCP port 8000 in its firewall. Start the backend with `start_server.bat`, then check `http://<host-ip>:8000/ping` from the phone browser before opening the APK. No USB or `adb reverse` is needed after installing this build.

**Important:** the backend needs its model weights, Python dependencies, and (for OCR) Tesseract. The model weights are not included in Git. The helper below prepares a portable copy from the active model files currently found in this workspace.

### Prepare model files for another laptop
1. On this laptop, double-click `backend/prepare_demo_models.bat`.
2. It copies the plate, helmet, and vehicle model weights into `backend/models/weights/`.
3. Copy the whole project folder, including `backend/models/weights/`, to the other laptop using a USB drive.
4. Install Python requirements and Tesseract on that laptop, then run `backend/start_server.bat`.
5. Keep the other laptop and phone on the same Wi-Fi/hotspot, and build the APK with that host's IP as shown above.

The helper uses the trained plate checkpoint at `Documents/runs/detect/train-3/weights/best.pt` and helmet checkpoint at `Documents/runs/detect/runs/helmet_detection/weights/helmet.pt`. The phone APK still needs a reachable backend; analysis runs on the backend host.

## Flutter setup
1. In your Flutter project, add to `pubspec.yaml` dependencies:
```yaml
dependencies:
  flutter:
    sdk: flutter
  cupertino_icons: ^1.0.8
  http: ^1.2.0
  image_picker: ^1.1.2
  url_launcher: ^6.3.1
  shared_preferences: ^2.3.2
  fl_chart: ^0.69.0
```
2. `flutter pub get`
3. Copy all files from `flutter_lib/` into your project's `lib/` folder (overwrite existing)
4. Confirm `backendIP` in `main.dart` matches your laptop's hotspot IP (`ipconfig`)
5. `flutter run -d <device-id>`

## What's real and tested in this version
- **Register/Login** — real SQLite user table, passwords hashed with bcrypt (never stored plain text), JWT tokens issued on login and required on every protected endpoint. Tested end-to-end: register → login → access history with token (200 OK) → access without token (401 rejected).
- **Upload history** — every video/photo analysis is saved to the database per-user and viewable in the History tab.
- **Analytics tab** — real bar chart (fl_chart) built from your actual saved history: total triple-riding/wrong-way/ambulance events, and road-risk level breakdown.
- **Home screen status indicators** — Backend/Database/App dots, checked live via a `/ping` call on load.
- **All the video/road ML pipeline fixes from earlier** — plate detection resolution fix, IOU-based triple-riding, deduplicated wrong-way events, gated Roboflow API calls (the real speed fix), capped helmet head-crop.

## What's still not done (say this plainly if asked)
No custom logo (explicitly deprioritized by you). Password reset/forgot-password flow doesn't exist — if you forget a test account password, just register a new username. No admin panel.

## Fastest path to a working demo from here
1. Run backend, `flutter run`
2. Register one account (e.g. `officer1` / a password)
3. Log in, try Video Analysis with a short clip first to confirm everything's wired
4. Check History tab shows it, check Analytics tab shows a bar
5. Then move to your real/longer demo footage
