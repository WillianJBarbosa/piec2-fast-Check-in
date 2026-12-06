@echo off
rem Liga o rosto rapido: FACIAL_DETECTOR=yunet no .env, com o retinaface como reserva quando o yunet nao achar o rosto.
rem No seu notebook a comparacao cai de uns 43 s para menos de 1 s. Para voltar ao modo antigo: desfazer-rosto-rapido.bat
rem Antes de ligar, rode testar-pessoa-diferente.bat com a foto de outra pessoa: o resultado nao pode ser "compativel".
setlocal
cd /d "%~dp0"
if not exist ".env" (
  echo Nao achei o arquivo .env nesta pasta. Abra este arquivo de dentro da pasta do projeto.
  goto fim
)
echo Antes:
findstr /b /c:"FACIAL_DETECTOR" .env
if errorlevel 1 echo (FACIAL_DETECTOR nao estava no .env: modo antigo, retinaface)
if /i "%~1"=="desfazer" goto desfazer
powershell -NoProfile -Command "$p=(Resolve-Path '.env').Path; $t=[IO.File]::ReadAllText($p); foreach ($par in @(@('FACIAL_DETECTOR','yunet'),@('FACIAL_DETECTOR_RESERVA','retinaface'))) { $k=$par[0]; $v=$par[1]; if ($t -match ('(?m)^'+$k+'=')) { $t=[regex]::Replace($t,'(?m)^'+$k+'=[^\r\n]*',$k+'='+$v) } else { if ($t.Length -gt 0 -and -not $t.EndsWith([string][char]10)) { $t += [Environment]::NewLine }; $t += $k+'='+$v+[Environment]::NewLine } }; [IO.File]::WriteAllText($p,$t,(New-Object Text.UTF8Encoding $false))"
goto depois
:desfazer
powershell -NoProfile -Command "$p=(Resolve-Path '.env').Path; $t=[IO.File]::ReadAllText($p); $t=[regex]::Replace($t,'(?m)^FACIAL_DETECTOR_RESERVA=[^\r\n]*(\r?\n)?',''); if ($t -match '(?m)^FACIAL_DETECTOR=') { $t=[regex]::Replace($t,'(?m)^FACIAL_DETECTOR=[^\r\n]*','FACIAL_DETECTOR=retinaface') } else { if ($t.Length -gt 0 -and -not $t.EndsWith([string][char]10)) { $t += [Environment]::NewLine }; $t += 'FACIAL_DETECTOR=retinaface' + [Environment]::NewLine }; [IO.File]::WriteAllText($p,$t,(New-Object Text.UTF8Encoding $false))"
:depois
echo Depois:
findstr /b /c:"FACIAL_DETECTOR" .env
echo.
echo Agora rode parar.bat e iniciar.bat, e espere a janela Servico Facial mostrar "facial aquecido".
:fim
echo.
pause
endlocal
