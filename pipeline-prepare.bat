@echo off
setlocal
cd /d "%~dp0"
title TotK Recomp - Prepare Full Pipeline Cache

echo ========================================================
echo  TotK Recomp - Build FULL Pipeline Cache Before Playing
echo ========================================================
echo.
if not exist "totk.exe" (
    echo [ERROR] totk.exe not found in this folder.
    echo Place pipeline-prepare.bat next to totk.exe and run it again.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

echo Building FULL pipeline-cache.bin ^(recorded pipeline-keys.bin + all prepared GPL stage libraries^)...
echo.
"%~dp0totk.exe" --prepare-pipelines
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo [DONE] FULL pipeline-cache.bin saved and ready to play.
) else (
    echo [ERROR] --prepare-pipelines exited with code %RC%.
)
if /i not "%~1"=="--no-pause" pause
exit /b %RC%
