@echo off
setlocal

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [Griductive] Script exited with error code %EXIT_CODE%.
    pause
)

exit /b %EXIT_CODE%
