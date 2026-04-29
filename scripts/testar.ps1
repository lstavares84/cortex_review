$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Suite de Testes' -ForegroundColor Cyan
Write-Host ''

try {
    Hide-KiepCursor

    if (!(Test-Path '.venv')) {
        Write-KiepErro 'Ambiente virtual nao encontrado.'
        Write-KiepErro 'Execute: .\scripts\instalar.ps1 -Dev'
        Show-KiepCursor
        exit 1
    }

    Write-KiepInfo 'Ativando ambiente virtual...'
    .\.venv\Scripts\Activate.ps1
    Write-KiepOK 'Ambiente virtual ativado.'

    Write-KiepInfo 'Garantindo dependencias de teste...'
    python -m pip install -q -r requirements-dev.txt | Out-Null
    Write-KiepOK 'Dependencias de teste prontas.'

    Write-KiepInfo 'Executando pytest...'
    Write-Host ''
    Show-KiepCursor

    python -m pytest
    $exitCode = $LASTEXITCODE

    Hide-KiepCursor
    Write-Host ''
    if ($exitCode -eq 0) {
        Write-KiepSemaforo 'VERDE' 'Todos os testes passaram.'
    } else {
        Write-KiepSemaforo 'VERMELHO' "Testes encerrados com falhas (codigo $exitCode)."
    }

} finally {
    Show-KiepCursor
    Write-Host ''
}
