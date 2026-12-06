@echo off
rem Igual ao iniciar.bat, mas deixa o totem acessivel para o celular (mesma rede Wi-Fi).
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar-tudo.ps1" -Celular %*
echo.
pause
