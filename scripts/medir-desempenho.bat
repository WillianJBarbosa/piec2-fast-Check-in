@echo off
rem Mede, neste computador, o tempo da leitura do documento (OCR) e da comparacao do rosto. Leva alguns minutos.
rem Opcoes: scripts\medir-desempenho.bat -Rapido     |     scripts\medir-desempenho.bat -Foto C:\caminho\minha_selfie.jpg
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0medir-desempenho.ps1" %*
echo.
pause
