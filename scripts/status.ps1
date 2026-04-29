$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Log em Tempo Real' -ForegroundColor Cyan
Write-Host ''

$ArquivoLog = '.\dados\logs\cortex_review.log'

if (!(Test-Path $ArquivoLog)) {
    Write-KiepAviso 'Arquivo de log nao encontrado. Nenhuma execucao registrada ainda.'
    Write-Host ''
    exit 0
}

Write-KiepInfo "Exibindo ultimas 60 linhas de: $ArquivoLog"
Write-KiepInfo 'Pressione Ctrl+C para sair.'
Write-Host ''

Get-Content $ArquivoLog -Tail 60 -Wait
