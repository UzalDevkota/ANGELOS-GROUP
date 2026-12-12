@echo off
cd /d "%~dp0"
echo.
echo Starting Angelos Group recruitment platform on this computer...
echo Open http://127.0.0.1:8765 in your browser.
echo Keep this window open while using the application.
echo Press Ctrl+C here to stop it.
echo.
runtime\python.exe app.py
pause
