@echo off
title TranscribeX - Video to Text
echo.
echo  ████████╗██████╗  █████╗ ███╗   ██╗███████╗ ██████╗██████╗ ██╗██████╗ ███████╗██╗  ██╗
echo     ╚══██╔══╝██╔══██╗██╔══██╗████╗  ██║██╔════╝██╔════╝██╔══██╗██║██╔══██╗██╔════╝╚██╗██╔╝
echo        ██║   ██████╔╝███████║██╔██╗ ██║███████╗██║     ██████╔╝██║██████╔╝█████╗   ╚███╔╝
echo        ██║   ██╔══██╗██╔══██║██║╚██╗██║╚════██║██║     ██╔══██╗██║██╔══██╗██╔══╝   ██╔██╗
echo        ██║   ██║  ██║██║  ██║██║ ╚████║███████║╚██████╗██║  ██║██║██████╔╝███████╗██╔╝ ██╗
echo        ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝
echo.
echo  Free, Open-Source, Offline Video to Text Transcription
echo  ─────────────────────────────────────────────────────────────
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

:: Install deps if needed
echo [Setup] Checking dependencies...
pip install -q -r requirements.txt

echo.
echo [Ready] Starting web server...
echo [Ready] Open your browser at: http://localhost:5000
echo [Ready] Press Ctrl+C to stop
echo.

:: Open browser after short delay
start "" /b cmd /c "timeout /t 2 >nul && start http://localhost:5000"

python server.py
pause
