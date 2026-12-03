# Smart Traffic Monitoring — Full App (Auth + Database + Analytics)

## Backend setup
1. Install Tesseract (if not already): https://github.com/UB-Mannheim/tesseract/wiki
2. `cd backend` → `pip install -r requirements.txt`
3. Fill in your Roboflow keys in `start_server.bat`
4. Double-click `start_server.bat` to run — a database file `app.db` is created automatically on first run (SQLite, no server install needed)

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
