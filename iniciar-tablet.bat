@echo off
rem Igual ao iniciar.bat, mas o totem fica acessivel para o tablet ou celular em HTTPS (a camera so abre em HTTPS).
rem Se o sistema ja estava rodando, de dois cliques em parar.bat antes, para o totem subir em HTTPS.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\iniciar-tudo.ps1" -Https %*
echo.
pause
