# Mede, neste computador, onde o tempo vai na leitura do documento (OCR) e na comparacao do rosto.
# Uso:  .\scripts\medir-desempenho.ps1 [-Rapido] [-Foto caminho\da\sua\selfie.jpg]
#       .\scripts\medir-desempenho.ps1 -Canvas [-Frente frente.jpg [-Verso verso.jpg]]   (so o OCR: da para reduzir a imagem da deteccao?)
#       .\scripts\medir-desempenho.ps1 -So rosto -Foto selfie.jpg [-Documento frente_do_rg.jpg]   (so o rosto; com -Documento compara selfie x documento)
#       .\scripts\medir-desempenho.ps1 -Canvas -Frente f.jpg -Verso v.jpg -Esperado esperado.json   (confere tambem os campos lidos)
#       .\scripts\medir-desempenho.ps1 -So rosto -Foto selfie.jpg -Documento rg.jpg -Lado selfie_de_lado.jpg   (testa tambem a prova de vida)
#       .\scripts\medir-desempenho.ps1 -So rosto -SoComparar -CompletoLento -Foto selfie.jpg -Documento foto_de_outra_pessoa.jpg   (teste de pessoa diferente)
# O resultado aparece na tela e fica em medir-desempenho.txt (so tempos e dados do computador, nada pessoal).
# Para um numero limpo, feche os servicos (OCR e facial) e programas pesados antes; depois, se quiser, rode de novo com tudo ligado.
param([switch]$Rapido, [switch]$Canvas, [string]$Foto = '', [string]$Frente = '', [string]$Verso = '', [string]$Documento = '', [string]$Esperado = '', [string]$Lado = '', [string]$So = '', [switch]$SoComparar, [switch]$CompletoLento)

$ErrorActionPreference = 'Continue'
$raiz = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$saida = Join-Path $raiz 'medir-desempenho.txt'
$env:PYTHONIOENCODING = 'utf-8'
$env:TF_CPP_MIN_LOG_LEVEL = '2'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Set-Content -Path $saida -Value ('Medicao de desempenho - ' + (Get-Date -Format 'yyyy-MM-dd HH:mm')) -Encoding UTF8
function Registrar([string]$texto) { Write-Host $texto; Add-Content -Path $saida -Value $texto -Encoding UTF8 }
function Secao([string]$titulo) { Registrar ''; Registrar "##### $titulo" }
$inicio = Get-Date
Write-Host "Resultado em: $saida"

Secao 'Computador'
try {
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    Registrar ('CPU: ' + $cpu.Name.Trim())
    Registrar ('nucleos fisicos: {0} | threads: {1} | clock maximo: {2} MHz | clock agora: {3} MHz | uso agora: {4}%' -f $cpu.NumberOfCores, $cpu.NumberOfLogicalProcessors, $cpu.MaxClockSpeed, $cpu.CurrentClockSpeed, $cpu.LoadPercentage)
    $sistema = Get-CimInstance Win32_OperatingSystem
    Registrar ('RAM: {0:N1} GB no total, {1:N1} GB livres' -f ($sistema.TotalVisibleMemorySize / 1MB), ($sistema.FreePhysicalMemory / 1MB))
    Registrar ('Windows: ' + $sistema.Caption + ' ' + $sistema.Version)
    foreach ($g in @(Get-CimInstance Win32_VideoController)) { Registrar ('Video: ' + $g.Name + ' (driver ' + $g.DriverVersion + ')') }
    $baterias = @(Get-CimInstance Win32_Battery)
    if ($baterias.Count -gt 0) {
        $estado = if ($baterias[0].BatteryStatus -eq 1) { 'NA BATERIA (o Windows costuma reduzir a CPU)' } else { 'na tomada' }
        Registrar ('Bateria: {0}% | {1}' -f $baterias[0].EstimatedChargeRemaining, $estado)
    } else {
        Registrar 'Bateria: nenhuma (computador de mesa)'
    }
    $plano = (powercfg /getactivescheme) -join ' '
    if ($plano -match '\(([^)]+)\)\s*$') { Registrar ('Plano de energia: ' + $Matches[1]) }
} catch {
    Registrar ('(nao consegui ler os dados do computador: ' + $_.Exception.GetType().Name + ')')
}

Secao 'O que esta rodando agora'
try {
    Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 8 | ForEach-Object {
        Registrar ('{0,-28} {1,6:N0} MB' -f $_.ProcessName, ($_.WorkingSet64 / 1MB))
    }
    foreach ($s in @(@('OCR', 8001), @('Facial', 8002))) {
        $ouvindo = Get-NetTCPConnection -State Listen -LocalPort $s[1] -ErrorAction SilentlyContinue
        if ($ouvindo) { Registrar ('Servico ' + $s[0] + ' (porta ' + $s[1] + ') esta no ar: ele consome CPU e memoria enquanto a medicao roda.') }
    }
} catch {
    Registrar ('(nao consegui listar os programas: ' + $_.Exception.GetType().Name + ')')
}

function AcharPython([string[]]$pastas) {
    foreach ($p in $pastas) {
        $c = Join-Path $raiz "$p\.venv\Scripts\python.exe"
        if (Test-Path $c) { return $c }
    }
    return $null
}
function Rodar([string]$titulo, [string]$py, [string]$pasta, [string[]]$argumentos) {
    Secao $titulo
    if (-not $py) { Registrar "Nao achei o .venv desta parte (veja o README de $pasta). Pulei."; return }
    Push-Location (Join-Path $raiz $pasta)
    try { & $py -u medir_tempo.py @argumentos 2>&1 | ForEach-Object { $l = [string]$_; if ($l -ne 'System.Management.Automation.RemoteException') { Registrar $l } } }
    finally { Pop-Location }
}

$argsOcr = @()
$argsFacial = @()
if ($Rapido) { $argsOcr += '--rapido'; $argsFacial += '--rapido' }
if ($SoComparar) { $argsFacial += '--so-comparar' }
if ($CompletoLento) { $argsFacial += '--completo-lento' }
if ($Canvas) { $argsOcr += '--canvas'; if (-not $So) { $So = 'ocr' } }
foreach ($par in @(@('--frente', $Frente), @('--verso', $Verso), @('--esperado', $Esperado))) {
    if ($par[1]) {
        if (Test-Path $par[1]) { $argsOcr += @($par[0], (Resolve-Path $par[1]).Path) }
        else { Registrar ('Nao achei o arquivo de ' + $par[0] + ' (' + $par[1] + '): a parte do OCR vai usar os documentos ficticios.') }
    }
}
if ($Foto) {
    if (Test-Path $Foto) { $argsFacial += @('--foto', (Resolve-Path $Foto).Path) }
    else { Registrar "Nao achei a foto informada ($Foto): a parte do rosto vai usar so a imagem sintetica." }
}
if ($Lado -and $Foto) {
    if (Test-Path $Lado) { $argsFacial += @('--lado', (Resolve-Path $Lado).Path) }
    else { Registrar "Nao achei a foto de lado informada ($Lado): a prova de vida nao sera testada." }
}
if ($Documento -and $Foto) {
    if (Test-Path $Documento) { $argsFacial += @('--documento', (Resolve-Path $Documento).Path) }
    else { Registrar "Nao achei a foto do documento informada ($Documento): o rosto sera medido sem comparar com o documento." }
}

if ($So -ne 'rosto') { Rodar 'Leitura do documento (OCR)' (AcharPython @('ocr-servico', 'ocr-prototipo')) 'ocr-prototipo' $argsOcr }
if ($So -ne 'ocr') { Rodar 'Comparacao do rosto' (AcharPython @('facial-servico', 'facial-prototipo')) 'facial-prototipo' $argsFacial }

Secao 'Fim'
Registrar ('Levou {0:N0} s. Envie o arquivo medir-desempenho.txt (ou cole o texto desta janela).' -f ((Get-Date) - $inicio).TotalSeconds)
