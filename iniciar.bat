@echo off
rem Um clique: sobe API, OCR, facial, PMS simulado, painel e totem.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\iniciar-tudo.ps1" %*
echo.
pause
