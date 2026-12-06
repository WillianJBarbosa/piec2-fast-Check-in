@echo off
rem Volta o rosto ao modo antigo (retinaface, sem detector de reserva).
cd /d "%~dp0.."
call "%~dp0ativar-rosto-rapido.bat" desfazer
