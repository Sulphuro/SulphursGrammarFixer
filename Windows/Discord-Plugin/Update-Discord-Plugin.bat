@echo off
REM Double-click to update the Discord plugin to the newest version.
cd /d "%~dp0"
if exist update.ps1 (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update.ps1"
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Windows/Discord-Plugin/update.ps1 | iex"
)
echo.
pause
