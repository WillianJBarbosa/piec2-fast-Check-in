@echo off
rem Liga a leitura rapida do RG: OCR_CANVAS_SIZE=1600 no .env (a deteccao do texto usa uma imagem menor).
rem No seu RG de teste: de 38 s para 20 s com os mesmos 4 campos. Para voltar ao modo completo: desfazer-ocr-rapido.bat
setlocal
cd /d "%~dp0"
if not exist ".env" (
  echo Nao achei o arquivo .env nesta pasta. Abra este arquivo de dentro da pasta do projeto.
  goto fim
)
echo Antes:
findstr /b /c:"OCR_CANVAS_SIZE" .env
if errorlevel 1 echo (OCR_CANVAS_SIZE nao estava no .env: modo completo)
if /i "%~1"=="desfazer" goto desfazer
powershell -NoProfile -Command "$p=(Resolve-Path '.env').Path; $t=[IO.File]::ReadAllText($p); if ($t -match '(?m)^OCR_CANVAS_SIZE=') { $t=[regex]::Replace($t,'(?m)^OCR_CANVAS_SIZE=[^\r\n]*','OCR_CANVAS_SIZE=1600') } else { if ($t.Length -gt 0 -and -not $t.EndsWith([string][char]10)) { $t += [Environment]::NewLine }; $t += 'OCR_CANVAS_SIZE=1600' + [Environment]::NewLine }; [IO.File]::WriteAllText($p,$t,(New-Object Text.UTF8Encoding $false))"
goto depois
:desfazer
powershell -NoProfile -Command "$p=(Resolve-Path '.env').Path; $t=[IO.File]::ReadAllText($p); $t=[regex]::Replace($t,'(?m)^OCR_CANVAS_SIZE=[^\r\n]*(\r?\n)?',''); [IO.File]::WriteAllText($p,$t,(New-Object Text.UTF8Encoding $false))"
:depois
echo Depois:
findstr /b /c:"OCR_CANVAS_SIZE" .env
if errorlevel 1 echo (OCR_CANVAS_SIZE fora do .env: modo completo)
echo.
echo Agora rode parar.bat e iniciar.bat, e espere a janela Servico OCR mostrar que aqueceu.
:fim
echo.
pause
endlocal
