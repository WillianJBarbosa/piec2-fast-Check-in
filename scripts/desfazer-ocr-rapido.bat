@echo off
rem Volta a leitura do RG ao modo completo (tira OCR_CANVAS_SIZE do .env).
cd /d "%~dp0.."
call "%~dp0ativar-ocr-rapido.bat" desfazer
