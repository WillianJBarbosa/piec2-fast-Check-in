@echo off
rem Um clique: cria a branch, faz os commits e envia para o GitHub.
setlocal
cd /d "%~dp0"
set RAMO=semana-07-12-site-painel

echo.
echo ===== Enviar o Fast Check-in para o GitHub =====
git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
  echo Esta pasta nao e um repositorio git. Abra o enviar-github.bat de dentro da pasta do projeto.
  goto fim
)

for /f "delims=" %%b in ('git branch --show-current') do set ATUAL=%%b
echo Branch atual: %ATUAL%
echo.
echo Commits que ainda nao foram para o GitHub nesta branch:
git log --oneline @{u}..HEAD 2>nul
echo (se nada apareceu acima, nao ha commits pendentes ou a branch ainda nao existe no GitHub)
echo.

if /i "%ATUAL%"=="%RAMO%" goto commits
git rev-parse --verify %RAMO% >nul 2>&1
if errorlevel 1 (
  echo Criando a branch %RAMO% ...
  git checkout -b %RAMO%
) else (
  echo Mudando para a branch %RAMO% ...
  git checkout %RAMO%
)
if errorlevel 1 (
  echo Nao consegui mudar de branch. Veja a mensagem acima.
  goto fim
)

:commits
echo.
echo --- Commit 1: site, painel v2 e scripts ---
git add . ":!totem-fast-checkin"
git commit -m "feat: site, painel v2 e scripts de um clique"
echo.
echo --- Commit 2: totem ---
git add totem-fast-checkin
git commit -m "feat(totem): novo visual, escolha de camera sem DroidCam, voltar e aviso de inatividade"

echo.
echo --- Situacao ---
git status --short
git log --oneline -5
echo.
echo ATENCAO: o repositorio e PUBLICO. Confira antes de enviar:
echo  - o rodape do site tem o telefone e o e-mail do Eduardo (site-fast-checkin\src\content.js);
echo  - os arquivos .env nao entram no envio (estao no .gitignore).
echo Se estiver tudo certo, tecle ENTER para enviar. Para cancelar, feche esta janela.
pause >nul

git push -u origin %RAMO%
if errorlevel 1 (
  echo.
  echo O envio falhou. Copie a mensagem acima e me mande.
) else (
  echo.
  echo Pronto! Branch %RAMO% enviada. Abra o GitHub para criar o Pull Request.
)

:fim
echo.
pause
endlocal
