@echo off
rem Atalho: mede a leitura do seu RG de teste e testa se da para reduzir a imagem da deteccao (OCR_CANVAS_SIZE).
rem Fotos e gabarito em ocr-prototipo\amostras (fora do GitHub). Resultado em medir-ocr-real.txt.
cd /d "%~dp0.."
call "%~dp0medir-desempenho.bat" -Canvas -Frente ocr-prototipo\amostras\meu_rg_frente.jpg -Verso ocr-prototipo\amostras\meu_rg_verso.jpg -Esperado ocr-prototipo\amostras\meu_rg_esperado.json
copy /y medir-desempenho.txt medir-ocr-real.txt >nul
echo.
echo Resultado salvo em medir-ocr-real.txt. Cole o conteudo no chat.
pause
