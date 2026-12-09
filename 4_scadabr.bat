@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Infrastructure\operar.ps1" scadabr
if errorlevel 1 (pause & exit /b 1)
echo ScadaBR em http://127.0.0.1:8080/ScadaBR na configuracao padrao.
exit /b 0
