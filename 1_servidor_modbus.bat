@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Infrastructure\operar.ps1" campo
if errorlevel 1 (pause & exit /b 1)
echo Equipamento pronto.
exit /b 0
