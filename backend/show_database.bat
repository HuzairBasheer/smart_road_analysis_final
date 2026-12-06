@echo off
setlocal
cd /d "%~dp0"

if not exist "app.db" (
  echo Database file not found beside this script: %CD%\app.db
  echo Start this backend once and create an account or run an analysis first.
  pause
  exit /b 1
)

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher was not found. Install Python or run this from the backend Python environment.
  pause
  exit /b 1
)

echo Reading app.db in READ-ONLY mode...
py -3 -c "import sqlite3; d=sqlite3.connect('file:app.db?mode=ro',uri=True); print('TABLES:',d.execute('SELECT name FROM sqlite_master WHERE type=? ORDER BY name',('table',)).fetchall()); print(); print('USERS (id, username, created):'); print(*d.execute('SELECT id,username,datetime(created_at,\'unixepoch\',\'localtime\') FROM users ORDER BY id').fetchall(),sep='\n'); print(); print('LATEST UPLOADS (id, user_id, type, filename, created):'); print(*d.execute('SELECT id,user_id,upload_type,filename,datetime(created_at,\'unixepoch\',\'localtime\') FROM uploads ORDER BY created_at DESC LIMIT 10').fetchall(),sep='\n'); d.close()"
if errorlevel 1 echo Database could not be read. Confirm this Python has SQLite support and app.db is valid.
echo.
pause
