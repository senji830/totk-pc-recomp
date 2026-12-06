@echo off
setlocal
cd /d "%~dp0"
title TotK Recomp - Warm Shader Pipeline Cache

echo ========================================================
echo  TotK Recomp - Compile / Warm Shader Pipeline Cache
echo ========================================================
echo.
if not exist "totk.exe" (
    echo [ERROR] totk.exe not found in this folder.
    echo Place warm-shader.bat next to totk.exe and run it again.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)
if not exist "shader-prepared.bin" (
    echo [ERROR] shader-prepared.bin not found in this folder.
    echo Run Prepare Shaders from setup first.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

echo Warming GPU driver shader cache (totk.exe --warm-shaders)...
echo.
"%~dp0totk.exe" --warm-shaders
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo [DONE] Shader pipeline cache is warmed and ready to play.
) else (
    echo [ERROR] warm-shaders exited with code %RC%.
)
if /i not "%~1"=="--no-pause" pause
exit /b %RC%
