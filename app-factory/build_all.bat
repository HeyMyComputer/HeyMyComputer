@echo off
REM Builds every app in apps\ (folders starting with _ are skipped)
cd /d "%~dp0"
python tools\build_app.py --all
pause
