$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

$raiz = Split-Path -Parent $PSScriptRoot

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi
Clear-Host

# ---------------------------------------------------------------------------
# BANNER
# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '  +----------------------------------------------------------+' -ForegroundColor Cyan
Write-Host '  |            CORTEX REVIEW v1.0                           |' -ForegroundColor Cyan
Write-Host '  |    Curadoria inteligente de livros e artigos            |' -ForegroundColor Cyan
Write-Host '  +----------------------------------------------------------+' -ForegroundColor Cyan
Write-Host '  |  Lucas S. Tavares                                       |' -ForegroundColor Cyan
Write-Host '  |  X: @lstavares84  |  github.com/lstavares84            |' -ForegroundColor Cyan
Write-Host '  |  linkedin.com/in/tavareslucas                           |' -ForegroundColor Cyan
Write-Host '  |  buymeacoffee.com/lstavares84                           |' -ForegroundColor Cyan
Write-Host '  +----------------------------------------------------------+' -ForegroundColor Cyan
Write-Host ''

Set-Location $raiz

try {
    Hide-KiepCursor

    # -----------------------------------------------------------------------
    # ETAPA 1 — Verificar .env
    # -----------------------------------------------------------------------
    Write-KiepInfo 'Verificando arquivo .env...'
    if (!(Test-Path '.env')) {
        Write-KiepAviso 'Arquivo .env nao encontrado.'
        Write-KiepAviso 'Copie .env.example para .env e configure suas chaves de API.'
        Write-Host ''
        Write-Host '  Guia de configuracao: SETUP_PT.md  |  SETUP_EN.md' -ForegroundColor Yellow
        Write-Host ''
        Show-KiepCursor
        exit 1
    }
    Write-KiepOK 'Arquivo .env encontrado.'

    # -----------------------------------------------------------------------
    # ETAPA 2 — Verificar/instalar ambiente virtual
    # -----------------------------------------------------------------------
    if (!(Test-Path '.venv')) {
        Write-KiepAviso 'Ambiente virtual nao encontrado. Executando instalador...'
        Write-Host ''
        Show-KiepCursor
        & "$raiz\scripts\instalar.ps1"
        if ($LASTEXITCODE -ne 0) {
            Hide-KiepCursor
            Write-KiepErro 'Falha na instalacao. Verifique os erros acima.'
            Show-KiepCursor
            exit 1
        }
        Hide-KiepCursor
        Write-KiepOK 'Ambiente virtual instalado.'
    } else {
        Write-KiepOK 'Ambiente virtual encontrado.'
    }

    # -----------------------------------------------------------------------
    # ETAPA 3 — Ativar venv
    # -----------------------------------------------------------------------
    Write-KiepInfo 'Ativando ambiente virtual...'
    & "$raiz\.venv\Scripts\Activate.ps1"
    Write-KiepOK 'Ambiente virtual ativado.'

    # -----------------------------------------------------------------------
    # ETAPA 4 — Detectar modo (primeira-varredura ou semanal)
    # -----------------------------------------------------------------------
    Write-KiepInfo 'Detectando modo de execucao...'
    $modo  = 'primeira-varredura'
    $banco = Join-Path $raiz 'dados\banco\cortex_review.db'
    if (Test-Path $banco) {
        $resultado = python "$raiz\scripts\_detectar_modo.py" 2>$null
        if ($resultado -and $resultado.Trim() -ne '') {
            $modo = $resultado.Trim()
        }
    }
    Write-KiepOK "Modo detectado: $modo"

    # -----------------------------------------------------------------------
    # ETAPA 5 — Executar pipeline
    # A saida detalhada eh produzida pelo proprio Python.
    # -----------------------------------------------------------------------
    Write-Host ''
    Write-KiepInfo 'Iniciando pipeline. Acompanhe o log abaixo...'
    Write-Host ''
    Show-KiepCursor   # restaura cursor durante o Python (output proprio)

    python -m cortex_review.executar --modo $modo --perfil rapido
    $exitCode = $LASTEXITCODE

    Hide-KiepCursor
    Write-Host ''

    # -----------------------------------------------------------------------
    # SEMAFORO FINAL
    # -----------------------------------------------------------------------
    if ($exitCode -eq 0) {
        Write-KiepSemaforo 'VERDE' 'Pipeline concluido com sucesso.'
    } else {
        Write-KiepSemaforo 'VERMELHO' "Pipeline encerrado com erros (codigo $exitCode)."
    }

    # -----------------------------------------------------------------------
    # Abrir painel HTML
    # -----------------------------------------------------------------------
    $painel = Join-Path $raiz 'dados\painel\cortex_review.html'
    if (Test-Path $painel) {
        Write-KiepInfo 'Abrindo painel HTML...'
        Start-Process $painel
    }

} finally {
    Show-KiepCursor
    Write-Host ''
    Write-Host '  X: @lstavares84  |  github.com/lstavares84  |  linkedin.com/in/tavareslucas  |  buymeacoffee.com/lstavares84' -ForegroundColor DarkCyan
    Write-Host ''
}
