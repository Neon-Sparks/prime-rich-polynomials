@echo off
rem Starts the prime project's control panel and opens it in the browser.
rem Keep this window open while you use the panel; closing it also ends a run in progress.
cd /d "%~dp0"
python panel\server.py
if errorlevel 1 pause
