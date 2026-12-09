@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Infrastructure\operar.ps1" backend
if errorlevel 1 (pause & exit /b 1)
echo API disponivel na porta HTTP configurada.
exit /b 0
