@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\uvicorn.exe" (
  ".venv\Scripts\uvicorn.exe" main:app --host 0.0.0.0 --port 8000
) else (
  uvicorn main:app --host 0.0.0.0 --port 8000
)
pause
