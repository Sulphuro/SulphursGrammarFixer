@echo off
setlocal
cd /d "%~dp0"
title Building Sulphur's Grammar Fixer

rem ---- find Python ----
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY goto nopython

rem ---- build environment ----
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
if not exist ".venv\Scripts\python.exe" goto novenv

echo.
echo [1/3] Installing the build tools (first time takes a minute)...
".venv\Scripts\python.exe" -m pip install -q --upgrade pip
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt pyinstaller
if errorlevel 1 goto fail

echo.
echo [2/3] Choose your logo...
rem tip: you can also drag a picture onto this file instead of using the picker
if defined SKIPLOGO (echo Keeping the current logo.) else ".venv\Scripts\python.exe" choose_logo.py %1
if errorlevel 1 goto fail

echo.
echo [3/3] Building the exe (takes a minute or two)...
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --name SulphursGrammarFixer --icon assets\icon.ico --add-data "assets;assets" --collect-all customtkinter --collect-submodules pynput --hidden-import PIL._tkinter_finder app.py
if errorlevel 1 goto fail

echo.
echo ==================================================================
echo  Done! Your program is here:
echo  %~dp0dist\SulphursGrammarFixer\SulphursGrammarFixer.exe
echo.
echo  Keep the whole SulphursGrammarFixer folder together (the exe needs the
echo  files next to it), but you can move the folder anywhere.
echo  Right-click the exe and choose "Pin to taskbar" or "Pin to Start".
echo.
echo  Want a zip to share with people? Run Make-Release.bat.
echo ==================================================================
if not defined NOPAUSE explorer /select,"%~dp0dist\SulphursGrammarFixer\SulphursGrammarFixer.exe"
if not defined NOPAUSE pause
exit /b 0

:nopython
echo.
echo Python was not found. Install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH" on the first screen, then run this file again.
if not defined NOPAUSE pause
exit /b 1

:novenv
echo.
echo Could not create the Python environment.
if not defined NOPAUSE pause
exit /b 1

:fail
echo.
echo Something went wrong, see the message above.
if not defined NOPAUSE pause
exit /b 1
