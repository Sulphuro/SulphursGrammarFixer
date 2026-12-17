@echo off
cd /d "%~dp0"
title Sulphur's Grammar Fixer - remove the Discord plugin
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Uninstall
