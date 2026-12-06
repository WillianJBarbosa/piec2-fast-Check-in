@echo off
rem Para tudo o que o iniciar.bat abriu.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\parar-tudo.ps1"
echo.
pause
