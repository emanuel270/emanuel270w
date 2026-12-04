@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python Launcher not found. Install Python 3.10+ from python.org.
    pause
    exit /b 1
)

where cmake >nul 2>nul
if errorlevel 1 (
    echo ERROR: CMake is required to build the cubiomes-bedrock engine.
    echo Install CMake and a C++ compiler, then run this file again.
    pause
    exit /b 1
)

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
    echo ERROR: Inno Setup 6 is required to build the installer.
    echo Install it from https://jrsoftware.org/isdl.php, then run this file again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto failed
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto failed

echo Installing build dependencies...
python -m pip install --upgrade pip
if errorlevel 1 goto failed
python -m pip install -r requirements.txt
if errorlevel 1 goto failed

echo Building single-file application...
python tools\make_icon.py
if errorlevel 1 goto failed
cmake -S native -B build\native -A x64
if errorlevel 1 goto failed
cmake --build build\native --config Release
if errorlevel 1 goto failed
ctest --test-dir build\native -C Release --output-on-failure
if errorlevel 1 goto failed
pyinstaller --noconfirm --clean --onefile --windowed --icon=assets\app.ico --add-data "assets\app.ico;assets" --add-data "assets\logo.png;assets" --add-data "licenses\cubiomes-bedrock-LICENSE.txt;licenses" --add-binary "build\native\bin\seedfinder_native.dll;." --name BedrockSeedExplorer app.py
if errorlevel 1 goto failed

echo Packaging Windows installer...
"%ISCC%" setup.iss
if errorlevel 1 goto failed

echo.
echo Installer created: "%CD%\dist\BedrockSeedExplorer-Setup.exe"
pause
exit /b 0

:failed
echo.
echo Build failed. Review the error above and ensure Python 3.10+, CMake, a C++ compiler, and Inno Setup 6 are installed.
pause
exit /b 1
