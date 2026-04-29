# =============================================================================
# KIEP — Kit Indicadores de Execucao PowerShell
# Cortex Review v1.0 — by Lucas S. Tavares (@lstavares84)
# github.com/lstavares84  |  linkedin.com/in/tavareslucas
# =============================================================================
# Dot-source este arquivo nos scripts que precisam de KIEP:
#   . "$PSScriptRoot\_kiep.ps1"
# =============================================================================

$global:_kiepFrame  = 0
$global:_kiepCursor = $true   # true = cursor visivel (estado inicial)

# ---------------------------------------------------------------------------
# ANSI
# ---------------------------------------------------------------------------
$script:ESC = [char]27

function Enable-KiepAnsi {
    <# Habilita processamento de codigos ANSI no console Windows (necessario
       para ocultar cursor e mover cursor). Falha silenciosamente se nao
       estiver em console. #>
    try {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class KiepConsole {
    [DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int n);
    [DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out int m);
    [DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, int m);
}
'@ -ErrorAction SilentlyContinue
        $h = [KiepConsole]::GetStdHandle(-11)   # STD_OUTPUT_HANDLE
        $mode = 0
        [KiepConsole]::GetConsoleMode($h, [ref]$mode) | Out-Null
        [KiepConsole]::SetConsoleMode($h, $mode -bor 4) | Out-Null  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    } catch { }
}

function Hide-KiepCursor {
    try { Write-Host -NoNewline "$script:ESC[?25l" } catch { }
    $global:_kiepCursor = $false
}

function Show-KiepCursor {
    try { Write-Host -NoNewline "$script:ESC[?25h" } catch { }
    $global:_kiepCursor = $true
}

# ---------------------------------------------------------------------------
# TIMESTAMP
# ---------------------------------------------------------------------------
function Get-KiepTs {
    return (Get-Date).ToString('HH:mm:ss')
}

# ---------------------------------------------------------------------------
# LOG INCREMENTAL (Forma 2)
# INFO    → azul
# OK      → verde
# ! AVISO → amarelo
# X ERRO  → vermelho
# ---------------------------------------------------------------------------
function Write-KiepInfo([string]$msg) {
    $ts = Get-KiepTs
    Write-Host "[$ts] INFO    | $msg" -ForegroundColor Cyan
}

function Write-KiepOK([string]$msg) {
    $ts = Get-KiepTs
    Write-Host "[$ts] OK      | $msg" -ForegroundColor Green
}

function Write-KiepAviso([string]$msg) {
    $ts = Get-KiepTs
    Write-Host "[$ts] ! AVISO | $msg" -ForegroundColor Yellow
}

function Write-KiepErro([string]$msg) {
    $ts = Get-KiepTs
    Write-Host "[$ts] X ERRO  | $msg" -ForegroundColor Red
}

# ---------------------------------------------------------------------------
# SEMAFORO (Forma 4)
# VERDE      → verde
# ! AMARELO  → amarelo
# X VERMELHO → vermelho
# ---------------------------------------------------------------------------
function Write-KiepSemaforo([string]$estado, [string]$msg) {
    $ts = Get-KiepTs
    switch ($estado) {
        'VERDE'    { Write-Host "[$ts] VERDE      | $msg" -ForegroundColor Green  }
        'AMARELO'  { Write-Host "[$ts] ! AMARELO  | $msg" -ForegroundColor Yellow }
        'VERMELHO' { Write-Host "[$ts] X VERMELHO | $msg" -ForegroundColor Red    }
        default    { Write-Host "[$ts] $estado | $msg" }
    }
}

# ---------------------------------------------------------------------------
# SPINNER COM ETAPAS (Forma 1)
# Uso: dentro de um loop, chame Show-KiepSpinner antes de Start-Sleep
#      Apos o loop, chame Clear-KiepSpinnerLine para limpar a linha
# ---------------------------------------------------------------------------
function Show-KiepSpinner([string]$msg, [int]$etapa = 0, [int]$total = 0) {
    $symbols = @('|', '/', '-', '\')
    $frame   = $global:_kiepFrame % 4
    if ($etapa -gt 0 -and $total -gt 0) {
        Write-Host -NoNewline "`r  $($symbols[$frame]) Etapa $etapa/$total`: $msg   "
    } else {
        Write-Host -NoNewline "`r  $($symbols[$frame]) $msg   "
    }
    $global:_kiepFrame++
}

function Clear-KiepSpinnerLine {
    Write-Host -NoNewline "`r$(' ' * 80)`r"
}

# ---------------------------------------------------------------------------
# BARRA ESTILO DOWNLOAD (Forma 3)
# Uso: Show-KiepBarra -Label "Lote 3/24" -Atual 3 -Total 24 [-Unidade "lotes"]
# Chame Clear-KiepSpinnerLine ao final para limpar a linha
# ---------------------------------------------------------------------------
function Show-KiepBarra([string]$Label, [int]$Atual, [int]$Total, [string]$Unidade = 'itens') {
    if ($Total -le 0) { return }
    $pct      = [math]::Round(($Atual / $Total) * 100, 1)
    $barWidth = 28
    $filled   = [int][math]::Round(($pct / 100) * $barWidth)
    $empty    = $barWidth - $filled
    $barra    = ([string][char]0x2588 * $filled) + ([string][char]0x2591 * $empty)
    $lab      = $Label.PadRight(18).Substring(0, [math]::Min(18, $Label.Length + (18 - $Label.Length)))
    Write-Host -NoNewline "`r  $lab [$barra] $($pct.ToString('F1'))% | $Atual/$Total $Unidade   "
}
