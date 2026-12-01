@echo off
setlocal
cd /d "%~dp0"

python -c "import sys; raise SystemExit(sys.version_info[0] != 3)" >nul 2>nul
if not errorlevel 1 (
    python tools\copy_server.py
    goto :eof
)

py -3 -c "import sys; raise SystemExit(sys.version_info[0] != 3)" >nul 2>nul
if not errorlevel 1 (
    py -3 tools\copy_server.py
    goto :eof
)

echo Python 3 was not found. Please install Python and add it to PATH.
pause
exit /b 1
