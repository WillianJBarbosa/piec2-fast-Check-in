<#
  Sobe tudo para a demonstracao: API, OCR, facial, PMS simulado, painel, totem e (se a pasta existir) o site.
  Normalmente voce nem precisa abrir este arquivo: de dois cliques em iniciar.bat.

  Uso (na pasta do repositorio):
      .\scripts\iniciar-tudo.ps1                  # sobe tudo e abre o painel e o totem no navegador
      .\scripts\iniciar-tudo.ps1 -Celular         # o totem fica acessivel para o celular (mesma rede Wi-Fi), em HTTP
      .\scripts\iniciar-tudo.ps1 -Https           # igual ao -Celular, mas em HTTPS: tablet e celular so abrem a camera em HTTPS (iniciar-tablet.bat)
      .\scripts\iniciar-tudo.ps1 -FalhasPms 2     # o PMS simulado falha 2 vezes antes de aceitar (mostra as tentativas)
      .\scripts\iniciar-tudo.ps1 -SemServicos     # so API e painel
      .\scripts\iniciar-tudo.ps1 -SemNavegador    # nao abre o navegador sozinho
  Servico que ja estiver rodando nao e aberto de novo. Para parar tudo: parar.bat.
  Sem usuario para entrar no painel (primeiro acesso, senha esquecida)? De dois cliques em scripts\criar-usuario.bat.
  Na primeira vez cria o arquivo .env (ignorado pelo git) com chaves aleatorias.
#>
param(
    [switch]$SemServicos,
    [switch]$Celular,
    [switch]$Https,
    [switch]$SemNavegador,
    [int]$FalhasPms = 0
)

$ErrorActionPreference = 'Stop'
if ($Https) { $Celular = $true }
$raiz = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $raiz '.env'

# 0) Estes arquivos precisam estar na pasta do projeto (a que tem o pom.xml e o .env.example), nao na pasta Downloads.
if (-not (Test-Path (Join-Path $raiz 'pom.xml')) -or -not (Test-Path (Join-Path $raiz '.env.example'))) {
    Write-Host 'A pasta scripts precisa ficar DENTRO da pasta do projeto (a que tem o pom.xml, o .env.example e as pastas painel-fast-checkin e totem-fast-checkin).' -ForegroundColor Red
    Write-Host "Pasta atual: $raiz"
    Write-Host 'Copie o iniciar.bat, o parar.bat e a pasta scripts para a pasta do projeto e rode de novo.'
    exit 1
}
$utf8 = New-Object Text.UTF8Encoding($false)

function Novo-Base64([int]$bytes) {
    $b = New-Object byte[] $bytes
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    [Convert]::ToBase64String($b)
}
function Novo-Hex([int]$bytes) {
    $b = New-Object byte[] $bytes
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    -join ($b | ForEach-Object { $_.ToString('x2') })
}

# 1) Primeira vez: cria o .env a partir do .env.example, com chaves aleatorias.
if (-not (Test-Path $envFile)) {
    Write-Host 'Primeira execucao: criando o arquivo .env (fica so no seu computador).'
    $senhaBanco = Read-Host 'Senha do usuario fast_checkin no PostgreSQL'
    $valores = @{
        DB_PASSWORD                  = $senhaBanco
        PERSONAL_DATA_ENCRYPTION_KEY = Novo-Base64 32
        JWT_SECRET                   = Novo-Base64 32
        ADMIN_USERNAME               = 'admin'
        ADMIN_PASSWORD               = Novo-Hex 8
        OCR_API_KEY                  = Novo-Hex 16
        FACIAL_API_KEY               = Novo-Hex 16
        PMS_API_KEY                  = Novo-Hex 16
        OCR_TIMEOUT_SECONDS          = '90'
    }
    $saida = foreach ($linha in Get-Content (Join-Path $raiz '.env.example')) {
        if ($linha -match '^([A-Z_]+)=') {
            $chave = $Matches[1]
            if ($valores.ContainsKey($chave)) { "$chave=$($valores[$chave])"; continue }
        }
        $linha
    }
    [IO.File]::WriteAllLines($envFile, [string[]]@($saida), $utf8)
    Write-Host "Pronto. Login do painel: usuario admin, senha $($valores.ADMIN_PASSWORD) (tambem esta no .env)."
    Write-Host 'Atencao: nao apague nem troque a PERSONAL_DATA_ENCRYPTION_KEY depois, ou os dados ja gravados deixam de abrir.'
}

# 1b) .env antigo sem a chave do PMS (M20): gera uma, sem mexer no resto.
if (-not (Select-String -Path $envFile -Pattern '^PMS_API_KEY=\S' -Quiet)) {
    $nova = Novo-Hex 16
    $achou = $false
    $linhas = foreach ($l in Get-Content $envFile) {
        if ($l -match '^PMS_API_KEY=') { $achou = $true; "PMS_API_KEY=$nova" } else { $l }
    }
    $linhas = @($linhas)
    if (-not $achou) { $linhas += "PMS_API_KEY=$nova" }
    [IO.File]::WriteAllLines($envFile, [string[]]$linhas, $utf8)
    Write-Host 'Chave do PMS simulado criada no .env.'
}

# 2) Carrega o .env nesta sessao (as janelas novas herdam as variaveis).
foreach ($linha in Get-Content $envFile) {
    if ($linha -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
foreach ($obrigatoria in 'DB_PASSWORD', 'PERSONAL_DATA_ENCRYPTION_KEY', 'JWT_SECRET', 'ADMIN_USERNAME', 'ADMIN_PASSWORD') {
    if (-not [Environment]::GetEnvironmentVariable($obrigatoria, 'Process')) {
        throw "A variavel $obrigatoria esta vazia no .env. Preencha e rode de novo."
    }
}
if ($FalhasPms -gt 0) { [Environment]::SetEnvironmentVariable('PMS_FALHAS_INICIAIS', "$FalhasPms", 'Process') }
else { [Environment]::SetEnvironmentVariable('PMS_FALHAS_INICIAIS', $null, 'Process') }

function Porta-Em-Uso([int]$porta) {
    [bool](Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue)
}

# Abre uma janela para o servico, a menos que a porta dele ja esteja em uso.
function Subir([string]$titulo, [int]$porta, [string]$pasta, [string]$comando) {
    if (Porta-Em-Uso $porta) {
        Write-Host "Ja estava rodando: $titulo (porta $porta)"
        return
    }
    $cmd = "`$Host.UI.RawUI.WindowTitle = '$titulo'; $comando"
    Start-Process powershell -WorkingDirectory $pasta -ArgumentList '-NoExit', '-ExecutionPolicy', 'Bypass', '-Command', $cmd | Out-Null
    Write-Host "Aberta: $titulo"
}

# Espera uma URL responder 200. Devolve $true ou $false.
function Esperar([string]$url, [int]$segundos) {
    $fim = (Get-Date).AddSeconds($segundos)
    while ((Get-Date) -lt $fim) {
        try {
            # 'porta:NNNN' so espera a porta abrir (o totem em HTTPS usa certificado proprio e nao da para testar por HTTP).
            if ($url -like 'porta:*') { if (Porta-Em-Uso ([int]$url.Substring(6))) { return $true } }
            elseif ((Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200) { return $true }
        } catch { }
        Start-Sleep -Seconds 2
    }
    return $false
}

$esperas = @()   # nome, url, segundos

# 3) API Java
Subir 'API Fast Check-in' 8080 $raiz 'mvn spring-boot:run'
$esperas += , @('API', 'http://localhost:8080/api/v1/health', 150)

# 4) Servicos Python (precisam do .venv, criado como nos README das pastas)
if (-not $SemServicos) {
    foreach ($s in @(@('OCR', 'ocr-servico', 8001), @('Facial', 'facial-servico', 8002))) {
        $pasta = Join-Path $raiz $s[1]
        $py = Join-Path $pasta '.venv\Scripts\python.exe'
        if (Test-Path $py) {
            Subir "Servico $($s[0])" $s[2] $pasta ".\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port $($s[2])"
            $esperas += , @($s[0], "http://127.0.0.1:$($s[2])/health", 240)
        } else {
            Write-Warning "Sem .venv em $($s[1]). Crie como no README da pasta; o servico $($s[0]) nao foi iniciado."
        }
    }

    # PMS simulado: so usa a biblioteca padrao, entao pode usar o Python do .venv do facial.
    $pastaPms = Join-Path $raiz 'pms-simulado'
    $pyPms = Join-Path $raiz 'facial-servico\.venv\Scripts\python.exe'
    if (-not (Test-Path $pyPms)) { $pyPms = 'python' }
    if (Test-Path $pastaPms) {
        Subir 'PMS simulado' 8003 $pastaPms "& '$pyPms' app.py"
        $esperas += , @('PMS', 'http://127.0.0.1:8003/health', 30)
    }
}

# 5) Painel (instala as dependencias na primeira vez)
$painel = Join-Path $raiz 'painel-fast-checkin'
if (Test-Path $painel) {
    Subir 'Painel' 5173 $painel 'npm.cmd install; npm.cmd run dev'
    $esperas += , @('Painel', 'http://localhost:5173', 180)
} else {
    Write-Warning 'Pasta painel-fast-checkin nao encontrada.'
}

# 6) Totem do hospede (precisa do .env do totem com o usuario de perfil Totem)
$totem = Join-Path $raiz 'totem-fast-checkin'
$totemOk = $false
if (Test-Path $totem) {
    if (Test-Path (Join-Path $totem '.env')) {
        $extra = ''
        $instalar = 'npm.cmd install'
        $urlTotem = 'http://localhost:5174'
        if ($Celular) { $extra = ' -- --host' }
        if ($Https) {
            # A camera do navegador so abre em HTTPS ou localhost, e o tablet acessa pelo IP do computador.
            # O totem passa a ser servido em HTTPS com certificado proprio (plugin instalado so para esta execucao).
            $env:TOTEM_HTTPS = '1'
            $instalar = 'npm.cmd install; npm.cmd install --no-save @vitejs/plugin-basic-ssl@1.2.0'
            $urlTotem = 'porta:5174'
        }
        if ($Https -and (Porta-Em-Uso 5174)) { Write-Warning 'O totem ja estava rodando (em HTTP, sem camera no tablet). De dois cliques em parar.bat e rode iniciar-tablet.bat de novo.' }
        Subir 'Totem' 5174 $totem "$instalar; npm.cmd run dev$extra"
        $esperas += , @('Totem', $urlTotem, 180)
        $totemOk = $true
    } else {
        Write-Warning 'Totem nao iniciado: copie totem-fast-checkin\.env.example para .env e preencha o usuario Totem (crie-o no painel, em Usuarios).'
    }
}

# 6b) Site de apresentacao (opcional: so sobe se a pasta site-fast-checkin existir). O botao "Sou cliente" dele abre o painel.
$site = Join-Path $raiz 'site-fast-checkin'
$siteOk = $false
if (Test-Path $site) {
    Subir 'Site' 5175 $site 'npm.cmd install; npm.cmd run dev'
    $esperas += , @('Site', 'http://localhost:5175', 180)
    $siteOk = $true
}

# 7) Espera tudo ficar de pe e mostra um resumo.
Write-Host ''
Write-Host 'Aguardando os servicos ficarem prontos (a API e o OCR levam cerca de 30 a 60 s)...'
$falhou = @()
foreach ($e in $esperas) {
    if (Esperar $e[1] $e[2]) { Write-Host ("  OK       {0}" -f $e[0]) -ForegroundColor Green }
    else { Write-Host ("  NAO SUBIU {0} (veja a janela dele)" -f $e[0]) -ForegroundColor Red; $falhou += $e[0] }
}
# 7b) Confere se o login do .env funciona (se nao funcionar, o painel diz "usuario ou senha incorretos").
if ($falhou -notcontains 'API') {
    $uLogin = [Environment]::GetEnvironmentVariable('ADMIN_USERNAME', 'Process')
    $sLogin = [Environment]::GetEnvironmentVariable('ADMIN_PASSWORD', 'Process')
    try {
        $corpo = @{ username = $uLogin; password = $sLogin } | ConvertTo-Json
        Invoke-RestMethod -Method Post -Uri 'http://localhost:8080/api/v1/auth/login' -ContentType 'application/json' -Body $corpo -TimeoutSec 15 | Out-Null
        Write-Host ("  OK       Login do painel ({0})" -f $uLogin) -ForegroundColor Green
    } catch {
        Write-Host ("  AVISO    O usuario '{0}' do .env nao conseguiu entrar (ele pode ja existir com outra senha, ou o banco esta sem usuarios). De dois cliques em scripts\criar-usuario.bat para criar ou redefinir." -f $uLogin) -ForegroundColor Yellow
    }
}
Write-Host ''
# IPs do computador na rede local (Wi-Fi ou cabo), para o tablet abrir o totem. Ignora VPN e redes virtuais (Radmin VPN,
# Hamachi, VirtualBox, VMware, Hyper-V, WSL...): o IP delas nao e alcancavel pelo tablet. So entram enderecos de rede
# privada (192.168.x.x, 10.x.x.x, 172.16 a 172.31); VPNs como o Radmin usam 26.x.x.x. Os que tem gateway (saem pelo
# roteador) vem primeiro.
function Ips-Da-Rede-Local {
    $virtual = 'Radmin|Hamachi|VPN|Virtual|VMware|VirtualBox|Hyper-V|vEthernet|WSL|Tailscale|ZeroTier|\bTAP\b|\bTUN\b|WireGuard|Bluetooth|Loopback|Npcap'
    $achados = @()
    try {
        foreach ($c in Get-NetIPConfiguration) {
            if ($c.NetAdapter.Status -ne 'Up' -or -not $c.IPv4Address) { continue }
            if ("$($c.InterfaceAlias) $($c.InterfaceDescription)" -match $virtual) { continue }
            foreach ($a in $c.IPv4Address) {
                if ($a.IPAddress -match '^(192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.)') {
                    $achados += [pscustomobject]@{ Ip = $a.IPAddress; Gateway = [bool]$c.IPv4DefaultGateway }
                }
            }
        }
    } catch { }
    return @($achados | Sort-Object -Property @{ Expression = 'Gateway'; Descending = $true } | ForEach-Object { $_.Ip })
}

if ($falhou.Count -eq 0) {
    Write-Host 'Tudo pronto.' -ForegroundColor Green
} else {
    Write-Host ('Atencao: ' + ($falhou -join ', ') + ' nao respondeu. Corrija pela janela dele e rode de novo (o que ja esta no ar nao abre duas vezes).') -ForegroundColor Yellow
}
Write-Host "Painel: http://localhost:5173   (login: $([Environment]::GetEnvironmentVariable('ADMIN_USERNAME','Process')) / senha no .env)"
if ($siteOk) { Write-Host 'Site:   http://localhost:5175   (o botao Sou cliente abre o painel)' }
if ($totemOk) {
    Write-Host 'Totem:  http://localhost:5174'
    if ($Https) {
        $ips = @(Ips-Da-Rede-Local)
        $ip = if ($ips.Count -gt 0) { $ips[0] } else { 'IP-DO-COMPUTADOR' }
        Write-Host "Tablet: abra https://${ip}:5174  (tablet e computador na mesma rede Wi-Fi)" -ForegroundColor Cyan
        if ($ips.Count -gt 1) { Write-Host ('        Se nao abrir, tente outro endereco deste computador: ' + (($ips | Select-Object -Skip 1 | ForEach-Object { "https://${_}:5174" }) -join '   ')) }
        if ($ips.Count -eq 0) { Write-Host '        Nao achei o IP da rede local. Abra o prompt, rode ipconfig e use o "Endereco IPv4" do Wi-Fi no lugar de IP-DO-COMPUTADOR.' -ForegroundColor Yellow }
        Write-Host '        O navegador avisa que a conexao nao e privada (certificado proprio): toque em Avancado e Continuar. E normal.'
        Write-Host '        Se o Windows perguntar sobre o Firewall (Node.js), permita em redes Privadas.'
    }
    elseif ($Celular) { Write-Host 'Celular: abra o endereco "Network" que aparece na janela Totem (celular e computador na mesma rede). Em HTTP a camera nao abre: use iniciar-tablet.bat.' }
}
Write-Host 'Dica: o servico facial aquece o modelo ao ligar (1 a 2 minutos; a janela Servico Facial mostra "facial aquecido"). A primeira leitura de documento tambem e lenta. Faca uma antes de gravar.'

if (-not $SemNavegador -and $falhou.Count -eq 0) {
    Start-Process 'http://localhost:5173'
    if ($totemOk -and -not $Celular) { Start-Process 'http://localhost:5174' }
    if ($siteOk) { Start-Process 'http://localhost:5175' }
}
