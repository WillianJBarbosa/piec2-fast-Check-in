@echo off
rem Sobe so a API e o painel (sem OCR, facial e PMS simulado). Bom para testar o login e as telas.
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar-tudo.ps1" -SemServicos %*
echo.
pause
