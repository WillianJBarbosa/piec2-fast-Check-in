<#
  Para tudo o que o scripts\iniciar-tudo.ps1 abriu: fecha as janelas e encerra os servicos.
  Uso: parar.bat (ou .\scripts\parar-tudo.ps1)
#>
$titulos = 'API Fast Check-in', 'Servico OCR', 'Servico Facial', 'PMS simulado', 'Painel', 'Totem', 'Site'

# Fecha as janelas (e os programas que rodam dentro delas).
foreach ($p in Get-Process powershell -ErrorAction SilentlyContinue) {
    if ($titulos -contains $p.MainWindowTitle) {
        Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        Write-Host "Fechada: $($p.MainWindowTitle)"
    }
}

# Garante que nada ficou escutando nas portas do projeto.
foreach ($porta in 8080, 8001, 8002, 8003, 5173, 5174, 5175) {
    $con = Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $con) {
        Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
        Write-Host "Encerrado o que usava a porta $porta"
    }
}
Write-Host 'Tudo parado.'
