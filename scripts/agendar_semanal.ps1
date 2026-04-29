$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Agendador de Tarefa Semanal' -ForegroundColor Cyan
Write-Host ''

try {
    Hide-KiepCursor

    $PastaProjeto  = (Get-Location).Path
    $CaminhoScript = Join-Path $PastaProjeto 'scripts\executar_semanal.ps1'

    Write-KiepInfo 'Configurando tarefa agendada no Windows Task Scheduler...'
    Write-KiepInfo "Script: $CaminhoScript"
    Write-KiepInfo 'Recorrencia: toda segunda-feira as 07:30'

    $Acao         = New-ScheduledTaskAction -Execute 'powershell.exe' `
                        -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$CaminhoScript`"" `
                        -WorkingDirectory $PastaProjeto
    $Gatilho      = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 7:30AM
    $Config       = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

    Register-ScheduledTask -TaskName 'CortexReviewSemanal' `
                           -Action $Acao -Trigger $Gatilho -Settings $Config `
                           -Description 'Cortex Review — execucao semanal automatica' `
                           -Force | Out-Null

    Write-Host ''
    Write-KiepSemaforo 'VERDE' 'Tarefa semanal criada: CortexReviewSemanal'
    Write-KiepInfo 'Para remover: Unregister-ScheduledTask -TaskName CortexReviewSemanal -Confirm:$false'

} catch {
    Write-KiepSemaforo 'VERMELHO' "Falha ao criar tarefa agendada: $_"
    exit 1
} finally {
    Show-KiepCursor
    Write-Host ''
}
