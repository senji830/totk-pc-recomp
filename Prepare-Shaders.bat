@echo off
setlocal
cd /d "%~dp0"
title TotK Recomp - Prepare & Pack Shaders

echo ========================================================
echo  TotK Recomp - Prepare Shaders + Pack Cache
echo ========================================================
echo.
if not exist "totk.exe" (
    echo [ERROR] totk.exe tidak ditemukan di folder ini.
    pause
    exit /b 1
)
if not exist "seed-programs.bin" (
    echo [ERROR] seed-programs.bin tidak ditemukan di folder ini.
    pause
    exit /b 1
)
if not exist "seed-answers.bin" (
    echo [ERROR] seed-answers.bin tidak ditemukan di folder ini.
    pause
    exit /b 1
)
if not exist "totk_xlate.exe" (
    echo [ERROR] totk_xlate.exe tidak ditemukan di folder ini.
    pause
    exit /b 1
)

echo [1/2] Menjalankan totk.exe --prepare-shaders ...
echo       ^(Translate seed shader + compile ke cache driver GPU^)
echo.
"%~dp0totk.exe" --prepare-shaders
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
    echo.
    echo [ERROR] --prepare-shaders gagal dengan kode %RC%.
    pause
    exit /b %RC%
)

echo.
if exist "build-kit\python\python.exe" if exist "build-kit\tools\pack_shader_cache.py" (
    echo [2/2] Mempaketkan shader-cache ke shader-cache.pack ^(hapus file lepas^)...
    echo.
    "%~dp0build-kit\python\python.exe" "%~dp0build-kit\tools\pack_shader_cache.py" "%~dp0shader-cache"
    set "RC=%ERRORLEVEL%"
    if not "%RC%"=="0" (
        echo.
        echo [WARN] Pack shader gagal dengan kode %RC%, tapi shader tetap bisa dipakai.
    )
) else (
    echo [2/2] Melewati pack ^(build-kit\tools\pack_shader_cache.py tidak ditemukan^).
)

echo.
echo [SELESAI] Shader cache sudah siap. Silakan buka totk.exe.
pause
exit /b 0
