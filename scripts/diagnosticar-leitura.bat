@echo off
rem Mostra o que o OCR realmente enxerga nas fotos de um documento, do jeito que o totem as envia (frente e verso
rem empilhados), em varias configuracoes, e confere com o gabarito. Leva alguns minutos por documento.
rem Antes, rode parar.bat: o EasyOCR e o sistema ligado juntos usam muita memoria e os tempos saem piores.
rem   scripts\diagnosticar-leitura.bat                              seus documentos de ocr-prototipo\amostras (nome_frente e nome_verso)
rem   scripts\diagnosticar-leitura.bat --capturas 2 --como meu_rg   as 2 ultimas imagens que o totem enviou (com o scripts\depurar-ocr.bat
rem                                                         ligado), conferidas com amostras\meu_rg_esperado.json
rem O relatorio vai para medir-leitura.txt. Ele traz dados do documento: o GitHub ignora medir-*.txt, nao publique.
setlocal
cd /d "%~dp0.."
set "PY="
if exist "ocr-servico\.venv\Scripts\python.exe" set "PY=ocr-servico\.venv\Scripts\python.exe"
if not defined PY if exist "ocr-prototipo\.venv\Scripts\python.exe" set "PY=ocr-prototipo\.venv\Scripts\python.exe"
if not defined PY (
  echo Nao achei o .venv do OCR. Veja o README de ocr-prototipo.
  goto fim
)
netstat -ano | findstr /r /c:":8001 .*LISTENING" >nul
if not errorlevel 1 (
  echo.
  echo ATENCAO: o servico OCR esta ligado ^(porta 8001^). Rode parar.bat antes: ligado junto, ele deixa a medicao lenta
  echo e pode faltar memoria. Tecle uma tecla para continuar assim mesmo, ou feche esta janela.
  pause >nul
)
"%PY%" -u ocr-prototipo\diagnosticar_leitura.py --saida medir-leitura.txt %*
echo.
echo Terminou. O relatorio esta em medir-leitura.txt. Me avise aqui no chat que terminou.
:fim
echo.
pause
endlocal
