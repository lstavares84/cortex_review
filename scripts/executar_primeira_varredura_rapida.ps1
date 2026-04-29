$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Primeira Varredura (perfil rapido)' -ForegroundColor Cyan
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

    Write-KiepInfo 'Iniciando primeira varredura (janela de 2 anos)...'
    Write-Host ''
    Show-KiepCursor

    python -m cortex_review.executar --modo primeira-varredura --perfil rapido
    $exitCode = $LASTEXITCODE

    Hide-KiepCursor
    Write-Host ''
    if ($exitCode -eq 0) {
        Write-KiepSemaforo 'VERDE' 'Primeira varredura concluida com sucesso.'
    } else {
        Write-KiepSemaforo 'VERMELHO' "Primeira varredura encerrada com erros (codigo $exitCode)."
    }

} finally {
    Show-KiepCursor
    Write-Host ''
}
