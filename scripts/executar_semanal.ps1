$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Execucao Semanal' -ForegroundColor Cyan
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

    Write-KiepInfo 'Iniciando execucao semanal...'
    Write-Host ''
    Show-KiepCursor

    python -m cortex_review.executar --modo semanal --perfil rapido
    $exitCode = $LASTEXITCODE

    Hide-KiepCursor
    Write-Host ''
    if ($exitCode -eq 0) {
        Write-KiepSemaforo 'VERDE' 'Execucao semanal concluida com sucesso.'
    } else {
        Write-KiepSemaforo 'VERMELHO' "Execucao semanal encerrada com erros (codigo $exitCode)."
    }

} finally {
    Show-KiepCursor
    Write-Host ''
}
