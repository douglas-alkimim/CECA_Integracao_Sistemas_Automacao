@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Infrastructure\operar.ps1" streamlit
if errorlevel 1 (pause & exit /b 1)
echo IHM em http://127.0.0.1:8501 na configuracao padrao.
exit /b 0
