@echo off
rem Lokale Vorschau der Vereinswebsite: http://localhost:8048
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0vorschau-server.ps1"
if errorlevel 1 pause
