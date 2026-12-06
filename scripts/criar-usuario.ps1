<#
  Cria um usuario do Fast Check-in direto no PostgreSQL. Se o nome ja existir, redefine a senha, o perfil e
  reativa o usuario. Serve para o primeiro acesso, para quem esqueceu a senha ou quando nao existe nenhum admin.
  Normalmente voce nem precisa abrir este arquivo: de dois cliques em scripts\criar-usuario.bat e responda as perguntas.

  Uso (na pasta do repositorio, a mesma do iniciar.bat):
      .\scripts\criar-usuario.ps1
      .\scripts\criar-usuario.ps1 -UsuarioBanco postgres    # se aparecer "permission denied to create extension"
  Le DB_URL, DB_USERNAME e DB_PASSWORD do arquivo .env (o mesmo da API). A senha do usuario novo e guardada como
  hash BCrypt, o mesmo formato que a API usa, e nao aparece na tela nem no .env.
  Precisa do psql (vem com o PostgreSQL) ou do banco rodando no Docker (container fast-checkin-db).
#>
param(
    [string]$UsuarioBanco = '',
    [string]$SenhaBanco = ''
)

$ErrorActionPreference = 'Continue'
$raiz = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $raiz '.env'

function Ler-Senha([string]$pergunta) {
    $s = Read-Host $pergunta -AsSecureString
    $p = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($p) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($p) }
}
function Aspas([string]$t) { return $t.Replace("'", "''") }

# 1) Dados do banco, vindos do .env
$cfg = @{}
if (Test-Path $envFile) {
    foreach ($linha in Get-Content $envFile) {
        if ($linha -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { $cfg[$Matches[1]] = $Matches[2].Trim() }
    }
}
$hostDb = 'localhost'; $portaDb = '5432'; $nomeDb = 'fast_checkin'
if ($cfg['DB_URL'] -match '^jdbc:postgresql://([^:/]+)(?::(\d+))?/([^?]+)') {
    $hostDb = $Matches[1]
    if ($Matches[2]) { $portaDb = $Matches[2] }
    $nomeDb = $Matches[3]
}
if (-not $UsuarioBanco) {
    if ($cfg['DB_USERNAME']) { $UsuarioBanco = $cfg['DB_USERNAME'] } else { $UsuarioBanco = 'fast_checkin' }
}
if (-not $SenhaBanco -and $UsuarioBanco -eq $cfg['DB_USERNAME']) { $SenhaBanco = $cfg['DB_PASSWORD'] }

# 2) Como falar com o banco: psql no computador ou psql dentro do container do Docker
$psql = $null
$cmd = Get-Command psql -ErrorAction SilentlyContinue
if ($cmd) { $psql = $cmd.Source }
if (-not $psql) {
    $achados = @(Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\psql.exe' -ErrorAction SilentlyContinue | Sort-Object FullName -Descending)
    if ($achados.Count -gt 0) { $psql = $achados[0].FullName }
}
$docker = $false
if (-not $psql -and (Get-Command docker -ErrorAction SilentlyContinue)) {
    $nomes = @(& docker ps --format '{{.Names}}' 2>$null)
    if ($nomes -contains 'fast-checkin-db') { $docker = $true }
}
if (-not $psql -and -not $docker) {
    Write-Host 'Nao achei o psql nem o banco no Docker (container fast-checkin-db).' -ForegroundColor Red
    Write-Host 'Alternativa: abra o pgAdmin, entre no banco fast_checkin > Query Tool, cole o arquivo scripts\criar-usuario.sql, edite usuario, senha e perfil e execute.'
    exit 1
}

# 3) Perguntas
Write-Host 'Criar ou redefinir um usuario do Fast Check-in'
Write-Host ''
$usuario = (Read-Host 'Nome do usuario (3 a 60 caracteres, ex.: recepcao)').Trim().ToLowerInvariant()
if ($usuario.Length -lt 3 -or $usuario.Length -gt 60) {
    Write-Host 'O nome do usuario precisa ter de 3 a 60 caracteres.' -ForegroundColor Red
    exit 1
}
Write-Host ''
Write-Host 'Perfil:  1 = Administrador   2 = Recepcionista   3 = Totem (autoatendimento)'
$op = (Read-Host 'Escolha 1, 2 ou 3').Trim()
$perfil = $null
if ($op -eq '1') { $perfil = 'ADMIN' } elseif ($op -eq '2') { $perfil = 'RECEPCIONISTA' } elseif ($op -eq '3') { $perfil = 'TOTEM' }
if (-not $perfil) {
    Write-Host 'Escolha 1, 2 ou 3.' -ForegroundColor Red
    exit 1
}
$senha = Ler-Senha 'Senha do usuario (minimo 8 caracteres)'
if ($senha.Length -lt 8) {
    Write-Host 'A senha precisa ter pelo menos 8 caracteres.' -ForegroundColor Red
    exit 1
}
if ($senha -cne (Ler-Senha 'Repita a senha')) {
    Write-Host 'As senhas nao sao iguais.' -ForegroundColor Red
    exit 1
}
if (-not $docker -and -not $SenhaBanco) { $SenhaBanco = Ler-Senha "Senha do usuario $UsuarioBanco no PostgreSQL" }

# 4) Grava no banco (a senha vai pelo teclado direto para o psql, sem arquivo temporario)
$sql = @'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
INSERT INTO app_users (id, username, password_hash, role, active, created_at)
VALUES (gen_random_uuid(), '@@USUARIO@@', crypt('@@SENHA@@', gen_salt('bf', 10)), '@@PERFIL@@', TRUE, now())
ON CONFLICT (username) DO UPDATE
    SET password_hash = EXCLUDED.password_hash, role = EXCLUDED.role, active = TRUE;
SELECT username AS usuario, role AS perfil, active AS ativo, created_at AS criado_em FROM app_users ORDER BY created_at;
'@
$sql = $sql.Replace('@@PERFIL@@', $perfil).Replace('@@SENHA@@', (Aspas $senha)).Replace('@@USUARIO@@', (Aspas $usuario))

$env:PGCLIENTENCODING = 'UTF8'
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Write-Host ''
if ($psql) {
    $env:PGPASSWORD = $SenhaBanco
    $saida = $sql | & $psql -h $hostDb -p $portaDb -U $UsuarioBanco -d $nomeDb -v ON_ERROR_STOP=1 -q -P pager=off -f - 2>&1
} else {
    $saida = $sql | & docker exec -i fast-checkin-db psql -U $UsuarioBanco -d $nomeDb -v ON_ERROR_STOP=1 -q -P pager=off -f - 2>&1
}
$codigo = $LASTEXITCODE
Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue

# nunca mostra a senha na tela, nem dentro de uma mensagem de erro
$texto = (@($saida) | ForEach-Object { "$_" }) -join "`n"
$texto = $texto.Replace($senha, '********')
Write-Host $texto

if ($codigo -ne 0) {
    Write-Host ''
    Write-Host 'Nao deu certo.' -ForegroundColor Red
    if ($texto -match 'permission denied|permiss.o negada|must be superuser|superusu.rio') {
        Write-Host 'Dica: o usuario do banco nao pode criar a extensao pgcrypto. Rode de novo como administrador do PostgreSQL:  .\scripts\criar-usuario.ps1 -UsuarioBanco postgres'
    } elseif ($texto -match 'password authentication failed|autentica..o do tipo senha falhou|falha na autentica') {
        Write-Host "Senha do banco incorreta. Confira DB_PASSWORD no arquivo .env (usuario do banco: $UsuarioBanco)."
    } elseif ($texto -match 'Connection refused|conex.o recusada|could not connect|n.o foi poss.vel conectar|connection to server') {
        Write-Host "Nao consegui falar com o PostgreSQL em ${hostDb}:${portaDb}. Ele esta ligado?"
    } elseif ($texto -match 'app_users') {
        Write-Host 'A tabela de usuarios ainda nao existe. Inicie a API uma vez (iniciar.bat) para ela criar as tabelas e rode de novo.'
    }
    exit 1
}
Write-Host ''
Write-Host "Pronto! Usuario '$usuario' (perfil $perfil) criado ou atualizado." -ForegroundColor Green
Write-Host 'Entre no painel (http://localhost:5173) com ele. Nao precisa reiniciar a API.'
