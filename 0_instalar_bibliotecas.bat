@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Infrastructure\operar.ps1" instalar
if errorlevel 1 (pause & exit /b 1)
echo Imagens instaladas.
exit /b 0
