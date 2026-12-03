@echo off
rem Starts the spiral control panel in the browser (this computer only). Keep this window open while you use it.
cd /d "%~dp0"
python -m spiral panel
if errorlevel 1 (
  echo.
  echo The panel could not start. The message above says why.
  pause
)
