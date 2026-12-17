@echo off
setlocal
cd /d "%~dp0"
title Making the release zip for Sulphur's Grammar Fixer

rem ---- change the version number here ----
set "VERSION=1.0"
set "NAME=Sulphurs Grammar Fixer v%VERSION%"

echo.
echo Step 1 of 2: building the program (the logo picker is skipped, your current logo is used).
set "NOPAUSE=1"
set "SKIPLOGO=1"
call Build-Exe.bat
if errorlevel 1 goto fail
if not exist "dist\SulphursGrammarFixer\SulphursGrammarFixer.exe" goto fail

echo.
echo Step 2 of 2: packing the zip...
if exist "release" rmdir /s /q "release"
mkdir "release\%NAME%"
xcopy "dist\SulphursGrammarFixer" "release\%NAME%" /e /i /q /y >nul
copy /y "release_extras\READ ME FIRST.txt" "release\%NAME%\READ ME FIRST.txt" >nul
if exist "release_extras\screenshot.png" copy /y "release_extras\screenshot.png" "release\%NAME%\screenshot.png" >nul
tar.exe -a -c -f "release\%NAME%.zip" -C "release" "%NAME%"
if errorlevel 1 powershell -NoProfile -Command "Compress-Archive -Path 'release\%NAME%' -DestinationPath 'release\%NAME%.zip' -Force"
if not exist "release\%NAME%.zip" goto fail

echo.
echo ==================================================================
echo  Done! Share this file:
echo  %~dp0release\%NAME%.zip
echo ==================================================================
explorer /select,"%~dp0release\%NAME%.zip"
pause
exit /b 0

:fail
echo.
echo Something went wrong, see the message above.
pause
exit /b 1
