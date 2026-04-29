$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Pendencias de Fontes' -ForegroundColor Cyan
Write-Host ''

$Arquivo = '.\dados\falhas_fontes\pendencias.json'

if (!(Test-Path $Arquivo)) {
    Write-KiepSemaforo 'VERDE' 'Nenhuma pendencia registrada.'
    Write-Host ''
    exit 0
}

Write-KiepInfo "Lendo pendencias: $Arquivo"
Write-Host ''

$conteudo = Get-Content $Arquivo -Raw
try {
    $json = $conteudo | ConvertFrom-Json
    $total = 0
    if ($json -is [System.Array]) { $total = $json.Count }
    elseif ($json.PSObject.Properties.Count -gt 0) { $total = $json.PSObject.Properties.Count }

    if ($total -gt 0) {
        Write-KiepSemaforo 'AMARELO' "Pendencias encontradas: $total"
    } else {
        Write-KiepSemaforo 'VERDE' 'Arquivo de pendencias vazio.'
    }
} catch {
    Write-KiepAviso 'Nao foi possivel contar pendencias — exibindo conteudo bruto.'
}

Write-Host ''
Write-Host $conteudo
Write-Host ''
