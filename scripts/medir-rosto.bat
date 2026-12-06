@echo off
rem Atalho: mede a comparacao do rosto (YuNet x RetinaFace) com a sua selfie e a frente do seu RG de teste
rem (fotos em facial-prototipo\amostras e ocr-prototipo\amostras, fora do GitHub). Resultado em medir-rosto.txt.
rem Se existir facial-prototipo\amostras\minha_selfie_de_lado.jpg (sua foto com o rosto virado), testa tambem a prova de vida.
cd /d "%~dp0.."
set "LADO="
if exist "facial-prototipo\amostras\minha_selfie_de_lado.jpg" set "LADO=-Lado facial-prototipo\amostras\minha_selfie_de_lado.jpg"
call "%~dp0medir-desempenho.bat" -So rosto -Foto facial-prototipo\amostras\minha_selfie.jpg -Documento ocr-prototipo\amostras\meu_rg_frente.jpg %LADO%
copy /y medir-desempenho.txt medir-rosto.txt >nul
echo.
echo Resultado salvo em medir-rosto.txt. Cole o conteudo no chat.
pause
