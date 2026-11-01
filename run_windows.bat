@echo off
REM Start main.py from this project directory using the available Python launcher.
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python main.py
) else (
    py -3 main.py
)
if errorlevel 1 pause
