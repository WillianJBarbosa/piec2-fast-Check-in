@echo off
rem Liga ou desliga a depuracao do OCR. Ligada, o servico grava as linhas que leu na ultima leitura em
rem ocr-prototipo\amostras\ultima-leitura.txt e guarda, em ocr-prototipo\amostras\capturas, a imagem exata que o totem
rem enviou, com um .txt ao lado (campos tirados e linhas lidas). Ficam as 12 ultimas; as mais antigas sao apagadas.
rem Tem dados do documento; a pasta amostras nao vai para o GitHub. Rode de novo para desligar (apaga tudo isso).
cd /d "%~dp0.."
set "FLAG=ocr-prototipo\amostras\DEPURAR.txt"
if exist "%FLAG%" goto desligar
type nul > "%FLAG%"
echo Depuracao do OCR LIGADA. Se o sistema estava ligado, rode parar.bat e depois iniciar.bat para carregar o codigo novo.
echo A cada leitura, a imagem recebida e o que o OCR leu vao para ocr-prototipo\amostras\capturas
echo Faca o check-in que deu problema e me avise: eu leio essa pasta.
echo Rode este atalho de novo para desligar.
goto fim
:desligar
del "%FLAG%"
if exist "ocr-prototipo\amostras\ultima-leitura.txt" del "ocr-prototipo\amostras\ultima-leitura.txt"
if exist "ocr-prototipo\amostras\capturas" rd /s /q "ocr-prototipo\amostras\capturas"
echo Depuracao do OCR DESLIGADA e as leituras guardadas foram apagadas.
:fim
echo.
pause
