@echo off
setlocal
cd /d "%~dp0"
set "WEIGHTS_DIR=models\weights"
if not exist "%WEIGHTS_DIR%" mkdir "%WEIGHTS_DIR%"

if not exist "%USERPROFILE%\Documents\runs\detect\train-3\weights\best.pt" (
  echo Missing plate weights: %USERPROFILE%\Documents\runs\detect\train-3\weights\best.pt
  pause
  exit /b 1
)
if not exist "%USERPROFILE%\Documents\runs\detect\runs\helmet_detection\weights\helmet.pt" (
  echo Missing helmet weights: %USERPROFILE%\Documents\runs\detect\runs\helmet_detection\weights\helmet.pt
  pause
  exit /b 1
)
if not exist "%WEIGHTS_DIR%\yolov8m.pt" if not exist "%~dp0yolov8m.pt" if not exist "%USERPROFILE%\Documents\yolov8m.pt" (
  echo Missing vehicle weights: backend\yolov8m.pt or Documents\yolov8m.pt
  echo If needed, let the current backend download yolov8m.pt before running this helper.
  pause
  exit /b 1
)

copy /Y "%USERPROFILE%\Documents\runs\detect\train-3\weights\best.pt" "%WEIGHTS_DIR%\plate_best.pt" >nul || exit /b 1
copy /Y "%USERPROFILE%\Documents\runs\detect\runs\helmet_detection\weights\helmet.pt" "%WEIGHTS_DIR%\helmet.pt" >nul || exit /b 1
if not exist "%WEIGHTS_DIR%\yolov8m.pt" if exist "%~dp0yolov8m.pt" copy /Y "%~dp0yolov8m.pt" "%WEIGHTS_DIR%\yolov8m.pt" >nul
if not exist "%WEIGHTS_DIR%\yolov8m.pt" copy /Y "%USERPROFILE%\Documents\yolov8m.pt" "%WEIGHTS_DIR%\yolov8m.pt" >nul
echo Demo weights are ready in %WEIGHTS_DIR%.
pause
