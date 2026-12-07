@echo off
setlocal
cd /d "%~dp0"
title TotK Recomp - Prepare Pipeline Cache

echo ========================================================
echo  TotK Recomp - Build Pipeline Cache Before Playing
echo ========================================================
echo.
if not exist "totk.exe" (
    echo [ERROR] totk.exe not found in this folder.
    echo Place pipeline-prepare.bat next to totk.exe and run it again.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

if exist "pipeline-keys.bin" (
    echo [1/2] Building pipeline-cache.bin from recorded pipeline-keys.bin + compute pipelines...
) else (
    echo [1/2] pipeline-keys.bin not found ^(building compute pipelines only^).
    echo       Tip: keep pipeline-keys.bin when deleting pipeline-cache.bin for a full offline rebuild.
)
echo.
"%~dp0totk.exe" --prepare-pipelines
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
    echo.
    echo [ERROR] --prepare-pipelines exited with code %RC%.
    if /i not "%~1"=="--no-pause" pause
    exit /b %RC%
)

echo.
if exist "shader-prepared.bin" (
    echo [2/2] Warming all prepared GPL stage libraries into GPU driver cache ^(--warm-shaders^)...
    echo.
    "%~dp0totk.exe" --warm-shaders
    set "RC=%ERRORLEVEL%"
    if not "%RC%"=="0" (
        echo.
        echo [WARN] --warm-shaders exited with code %RC%.
    )
) else (
    echo [2/2] Skipping --warm-shaders ^(shader-prepared.bin not found^).
)

echo.
echo [DONE] pipeline-cache.bin and GPU driver cache are ready to play.
if /i not "%~1"=="--no-pause" pause
exit /b 0
