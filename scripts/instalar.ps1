param([switch]$Dev)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Instalador' -ForegroundColor Cyan
Write-Host '  Lucas S. Tavares (@lstavares84)' -ForegroundColor DarkCyan
Write-Host ''

try {
    Hide-KiepCursor

    # -----------------------------------------------------------------------
    # ETAPA 1 — Ambiente virtual
    # -----------------------------------------------------------------------
    if (!(Test-Path '.venv')) {
        Write-KiepInfo 'Criando ambiente virtual Python...'
        python -m venv .venv
        Write-KiepOK 'Ambiente virtual criado.'
    } else {
        Write-KiepOK 'Ambiente virtual ja existe.'
    }

    # -----------------------------------------------------------------------
    # ETAPA 2 — Ativar venv
    # -----------------------------------------------------------------------
    Write-KiepInfo 'Ativando ambiente virtual...'
    .\.venv\Scripts\Activate.ps1
    Write-KiepOK 'Ambiente virtual ativado.'

    # -----------------------------------------------------------------------
    # ETAPA 3 — Atualizar pip
    # -----------------------------------------------------------------------
    Write-KiepInfo 'Atualizando pip...'
    python -m pip install --upgrade pip --quiet
    Write-KiepOK 'pip atualizado.'

    # -----------------------------------------------------------------------
    # ETAPA 4 — Instalar dependencias
    # -----------------------------------------------------------------------
    if ($Dev) {
        Write-KiepInfo 'Instalando dependencias de desenvolvimento (pytest incluido)...'
        pip install -r requirements-dev.txt --quiet
        Write-KiepOK 'Dependencias de desenvolvimento instaladas.'
    } else {
        Write-KiepInfo 'Instalando dependencias...'
        pip install -r requirements.txt --quiet
        Write-KiepOK 'Dependencias instaladas.'
    }

    # -----------------------------------------------------------------------
    # ETAPA 5 — Registrar pacote local
    # -----------------------------------------------------------------------
    Write-KiepInfo 'Registrando pacote cortex-review...'
    pip install -e . --quiet
    Write-KiepOK 'Pacote registrado.'

    # -----------------------------------------------------------------------
    # ETAPA 6 — Criar .env se nao existir
    # -----------------------------------------------------------------------
    if (!(Test-Path '.env')) {
        Write-KiepInfo 'Criando .env a partir do .env.example...'
        Copy-Item '.env.example' '.env'
        Write-KiepAviso 'Arquivo .env criado. Configure suas chaves de API antes da primeira execucao.'
        Write-KiepAviso 'Consulte SETUP_PT.md ou SETUP_EN.md para instrucoes.'
    } else {
        Write-KiepOK 'Arquivo .env ja existe.'
    }

    Write-Host ''
    Write-KiepSemaforo 'VERDE' 'Instalacao concluida com sucesso.'

} catch {
    Write-KiepSemaforo 'VERMELHO' "Falha na instalacao: $_"
    exit 1
} finally {
    Show-KiepCursor
    Write-Host ''
}
