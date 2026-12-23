@echo off
REM Usage: build_one.bat pdf-editor
cd /d "%~dp0"
python tools\build_app.py %*
pause
