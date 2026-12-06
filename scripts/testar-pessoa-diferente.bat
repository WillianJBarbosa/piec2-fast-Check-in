@echo off
rem Teste de "pessoa diferente": compara a SUA selfie com a foto de OUTRA pessoa (que autorizou) no lugar do documento.
rem Resultado esperado: diferente ou revisar. Se aparecer "compativel" para outra pessoa, NAO ligue o rosto rapido.
rem Use: de dois cliques (usa facial-prototipo\amostras\outra_pessoa.jpg, se existir), ou arraste outra foto para cima deste arquivo.
rem Compara os detectores yunet e retinaface (leva uns 2 a 3 minutos) e salva medir-pessoa-diferente.txt (so numeros).
cd /d "%~dp0.."
set "OUTRA=%~1"
if not defined OUTRA if exist "facial-prototipo\amostras\outra_pessoa.jpg" set "OUTRA=facial-prototipo\amostras\outra_pessoa.jpg"
if not defined OUTRA set /p OUTRA=Caminho da foto da outra pessoa (arraste o arquivo para esta janela e tecle ENTER): 
if not defined OUTRA goto fim
set "OUTRA=%OUTRA:"=%"
if not exist "%OUTRA%" goto naoachou
call "%~dp0medir-desempenho.bat" -So rosto -SoComparar -CompletoLento -Foto facial-prototipo\amostras\minha_selfie.jpg -Documento "%OUTRA%"
copy /y medir-desempenho.txt medir-pessoa-diferente.txt >nul
echo.
echo Resultado salvo em medir-pessoa-diferente.txt. Cole o conteudo no chat.
goto fim
:naoachou
echo Nao achei o arquivo: %OUTRA%
:fim
echo.
pause
