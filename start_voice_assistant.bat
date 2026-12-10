@echo off
rem Double-click to start the voice assistant. It opens http://localhost:8765 in your browser.
cd /d "%~dp0"
python atria_voice\server.py
pause
