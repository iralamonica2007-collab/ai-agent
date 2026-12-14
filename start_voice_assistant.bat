@echo off
rem Double-click to start the voice assistant. It opens http://localhost:8765 in your browser.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python is not installed. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH", then double-click this file again. & pause & exit /b 1)
rem First time only: the two packages the voice assistant needs (Chrome itself must be installed).
python -c "import playwright, edge_tts" 2>nul || (echo Getting FormMitra ready, one time only... & python -m pip install --quiet playwright edge-tts)
python atria_voice\server.py
pause
