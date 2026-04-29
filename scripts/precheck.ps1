$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Pre-check de Ambiente' -ForegroundColor Cyan
Write-Host ''

try {
    Hide-KiepCursor

    if (!(Test-Path '.venv')) {
        Write-KiepErro 'Ambiente virtual nao encontrado.'
        Write-KiepErro 'Execute: .\scripts\instalar.ps1'
        Show-KiepCursor
        exit 1
    }

    Write-KiepInfo 'Ativando ambiente virtual...'
    .\.venv\Scripts\Activate.ps1
    Write-KiepOK 'Ambiente virtual ativado.'

    Write-KiepInfo 'Executando pre-checks. Acompanhe o log abaixo...'
    Write-Host ''
    Show-KiepCursor

    python -m cortex_review.executar_precheck
    $exitCode = $LASTEXITCODE

    Hide-KiepCursor
    Write-Host ''
    if ($exitCode -eq 0) {
        Write-KiepSemaforo 'VERDE' 'Todos os pre-checks passaram.'
    } else {
        Write-KiepSemaforo 'VERMELHO' "Pre-check encerrado com erros (codigo $exitCode)."
    }

} finally {
    Show-KiepCursor
    Write-Host ''
}
