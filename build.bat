@echo off
echo ===================================================
echo  OmniCast — Build EXE
echo  Omataz Media  ^|  www.omatazmedia.com.ng
echo ===================================================

:: Clean previous build output only (keep app.spec)
if exist dist  rmdir /s /q dist
if exist build rmdir /s /q build

echo Running PyInstaller using existing app.spec...
.\venv\Scripts\pyinstaller app.spec

if %ERRORLEVEL% neq 0 (
    echo ===================================================
    echo  ERROR: Build failed. Check output above.
    echo ===================================================
    exit /b %ERRORLEVEL%
)

echo ===================================================
echo  SUCCESS! Executable is at:
echo    dist\OmniCast.exe
echo ===================================================
pause
