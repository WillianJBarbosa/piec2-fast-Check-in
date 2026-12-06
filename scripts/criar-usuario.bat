@echo off
rem Cria ou redefine um usuario do Fast Check-in direto no PostgreSQL.
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0criar-usuario.ps1" %*
echo.
pause
