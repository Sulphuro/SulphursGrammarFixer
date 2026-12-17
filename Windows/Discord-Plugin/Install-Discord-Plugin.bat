@echo off
cd /d "%~dp0"
title Sulphur's Grammar Fixer - Discord plugin installer
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
