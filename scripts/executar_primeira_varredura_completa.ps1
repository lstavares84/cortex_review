$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Primeira Varredura Completa (perfil normal)' -ForegroundColor Cyan
Write-Host ''

try {
    Hide-KiepCursor

    if (!(Test-Path '.venv')) {
        Write-KiepErro 'Ambiente virtual nao encontrado. Execute: .\scripts\instalar.ps1'
        Show-KiepCursor
        exit 1
    }

    Write-KiepInfo 'Ativando ambiente virtual...'
    .\.venv\Scripts\Activate.ps1
    Write-KiepOK 'Ambiente virtual ativado.'

    Write-KiepInfo 'Iniciando primeira varredura completa (janela de 2 anos, perfil normal)...'
    Write-KiepAviso 'Esta execucao pode levar mais de 1 hora dependendo do volume de itens.'
    Write-Host ''
    Show-KiepCursor

    python -m cortex_review.executar --modo primeira-varredura --perfil normal
    $exitCode = $LASTEXITCODE

    Hide-KiepCursor
    Write-Host ''
    if ($exitCode -eq 0) {
        Write-KiepSemaforo 'VERDE' 'Primeira varredura completa concluida com sucesso.'
    } else {
        Write-KiepSemaforo 'VERMELHO' "Primeira varredura encerrada com erros (codigo $exitCode)."
    }

} finally {
    Show-KiepCursor
    Write-Host ''
}
