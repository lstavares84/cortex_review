$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding          = [System.Text.Encoding]::UTF8

. "$PSScriptRoot\_kiep.ps1"

Enable-KiepAnsi

Write-Host ''
Write-Host '  Cortex Review v1.0 — Scanner de Segredos' -ForegroundColor Cyan
Write-Host '  Verifique antes de qualquer commit ou upload publico.' -ForegroundColor DarkGray
Write-Host ''

# ─── Configuracao ─────────────────────────────────────────────────────────────

$RaizProjeto = (Get-Item "$PSScriptRoot\..").FullName

# Arquivos e pastas proibidos de existirem no repo publico
$ArquivosProibidos = @(
    '.env',
    '*.db',
    '*.sqlite',
    '*.sqlite3'
)

$PastasProibidas = @(
    'dados\banco',
    'dados\logs',
    'dados\relatorios_txt',
    'dados\exportacoes_csv',
    'dados\lotes',
    'biblioteca',
    '.venv'
)

# Extensoes de arquivo a escanear por conteudo
$ExtensoesEscanear = @('*.py','*.ps1','*.bat','*.env','*.yaml','*.yml','*.json','*.txt','*.md','*.cfg','*.ini','*.toml')

# Padroes de segredos (regex) com nivel de severidade
$Padroes = @(
    @{ Nome = 'Anthropic API Key';    Regex = 'sk-ant-[A-Za-z0-9_\-]{20,}';                     Severity = 'CRITICO' },
    @{ Nome = 'Google API Key';       Regex = 'AIza[A-Za-z0-9_\-]{35}';                          Severity = 'CRITICO' },
    @{ Nome = 'AWS Access Key';       Regex = 'AKIA[A-Z0-9]{16}';                                Severity = 'CRITICO' },
    @{ Nome = 'Chave privada PEM';    Regex = '-----BEGIN (RSA|EC|DSA|OPENSSH) PRIVATE KEY-----'; Severity = 'CRITICO' },
    @{ Nome = 'Token JWT';            Regex = 'eyJ[A-Za-z0-9_\-]{30,}\.[A-Za-z0-9_\-]{10,}';   Severity = 'CRITICO' },
    @{ Nome = 'Senha em .env real';   Regex = '^SENHA_APP_EMAIL=[^\s\$]{4,}';                    Severity = 'CRITICO' },
    @{ Nome = 'Chave Semantic Scholar'; Regex = 'CHAVE_API_SEMANTIC_SCHOLAR=[A-Za-z0-9]{10,}';   Severity = 'ALTO'    },
    @{ Nome = 'Chave OpenAlex paga';  Regex = 'CHAVE_API_OPENALEX=[A-Za-z0-9]{8,}';             Severity = 'ALTO'    },
    @{ Nome = 'Chave ANTHROPIC em codigo'; Regex = 'CHAVE_API_ANTHROPIC\s*=\s*sk-ant-';         Severity = 'ALTO'    },
    @{ Nome = 'sk- generico';         Regex = '"sk-[A-Za-z0-9]{20,}"';                           Severity = 'MEDIO'   },
    @{ Nome = 'Bearer token';         Regex = 'Bearer [A-Za-z0-9_\-\.]{20,}';                   Severity = 'MEDIO'   },
    @{ Nome = 'Password hardcoded';   Regex = 'password\s*=\s*["''][^"'']{6,}["'']';            Severity = 'MEDIO'   }
)

# ─── Contadores ───────────────────────────────────────────────────────────────

$TotalCritico = 0
$TotalAlto    = 0
$TotalMedio   = 0
$TotalAviso   = 0

# ─── 1. Verificar arquivos proibidos ──────────────────────────────────────────

Write-KiepInfo 'Verificando arquivos e pastas proibidos...'

foreach ($pasta in $PastasProibidas) {
    $caminho = Join-Path $RaizProjeto $pasta
    if (Test-Path $caminho) {
        Write-KiepAviso "Pasta com dados sensiveis encontrada: $pasta"
        Write-KiepAviso "  Confirme que esta pasta esta no .gitignore antes de qualquer upload."
        $TotalAviso++
    }
}

foreach ($padrao in $ArquivosProibidos) {
    $encontrados = Get-ChildItem $RaizProjeto -Recurse -Filter $padrao -ErrorAction SilentlyContinue |
                   Where-Object { $_.FullName -notmatch '\\.venv\\' -and $_.FullName -notmatch '\\.git\\' }
    foreach ($arq in $encontrados) {
        $rel = $arq.FullName.Replace($RaizProjeto, '').TrimStart('\')
        if ($rel -eq '.env') {
            Write-KiepErro "Arquivo .env encontrado na raiz. NUNCA suba este arquivo para o GitHub."
            $TotalCritico++
        } elseif ($rel -like '*.db' -or $rel -like '*.sqlite*') {
            Write-KiepAviso "Banco de dados encontrado: $rel — confirme que esta no .gitignore."
            $TotalAviso++
        }
    }
}

# ─── 2. Escanear conteudo dos arquivos ────────────────────────────────────────

Write-KiepInfo 'Escaneando conteudo dos arquivos por padroes de segredos...'

$arquivosEscaneados = 0
$achados = [System.Collections.Generic.List[hashtable]]::new()

foreach ($ext in $ExtensoesEscanear) {
    $lista = Get-ChildItem $RaizProjeto -Recurse -Filter $ext -ErrorAction SilentlyContinue |
             Where-Object {
                 $_.FullName -notmatch '\\.venv\\'  -and
                 $_.FullName -notmatch '\\.git\\'   -and
                 $_.FullName -notmatch '\\__pycache__\\'
             }

    foreach ($arq in $lista) {
        $arquivosEscaneados++
        $rel = $arq.FullName.Replace($RaizProjeto, '').TrimStart('\')

        # Pular .env.example (e apenas ele) — e o proprio script de scan
        if ($rel -eq '.env.example' -or $rel -eq 'scripts\scan_secrets.ps1') { continue }

        try {
            $linhas = Get-Content $arq.FullName -Encoding UTF8 -ErrorAction SilentlyContinue
            if (-not $linhas) { continue }

            for ($i = 0; $i -lt $linhas.Count; $i++) {
                $linha = $linhas[$i]
                foreach ($padrao in $Padroes) {
                    if ($linha -match $padrao.Regex) {
                        $achados.Add(@{
                            Arquivo   = $rel
                            Linha     = $i + 1
                            Severity  = $padrao.Severity
                            Nome      = $padrao.Nome
                            Trecho    = ($linha.Trim()).Substring(0, [Math]::Min(80, $linha.Trim().Length))
                        })
                    }
                }
            }
        } catch { <# ignora erros de leitura #> }
    }
}

# ─── 3. Exibir achados ────────────────────────────────────────────────────────

if ($achados.Count -gt 0) {
    Write-Host ''
    Write-Host '  ── Achados ─────────────────────────────────────────────────' -ForegroundColor Yellow

    foreach ($a in $achados) {
        $cor = switch ($a.Severity) {
            'CRITICO' { 'Red' }
            'ALTO'    { 'Red' }
            'MEDIO'   { 'Yellow' }
            default   { 'Cyan' }
        }
        Write-Host "  [$($a.Severity)] $($a.Nome)" -ForegroundColor $cor
        Write-Host "    Arquivo: $($a.Arquivo)  (linha $($a.Linha))" -ForegroundColor DarkGray
        Write-Host "    Trecho:  $($a.Trecho)" -ForegroundColor DarkGray
        Write-Host ''

        switch ($a.Severity) {
            'CRITICO' { $TotalCritico++ }
            'ALTO'    { $TotalAlto++ }
            'MEDIO'   { $TotalMedio++ }
        }
    }
}

# ─── 4. Resultado final ───────────────────────────────────────────────────────

Write-Host ''
Write-KiepInfo "Arquivos escaneados: $arquivosEscaneados"
Write-KiepInfo "Achados: $TotalCritico critico(s) | $TotalAlto alto(s) | $TotalMedio medio(s) | $TotalAviso aviso(s)"
Write-Host ''

if ($TotalCritico -gt 0) {
    Write-KiepSemaforo 'VERMELHO' "BLOQUEADO — $TotalCritico segredo(s) critico(s) encontrado(s). Corrija antes do commit."
    Write-Host ''
    exit 1
} elseif ($TotalAlto -gt 0) {
    Write-KiepSemaforo 'AMARELO' "$TotalAlto achado(s) de severidade ALTA. Revise antes de subir."
    Write-Host ''
    exit 1
} elseif ($TotalMedio -gt 0 -or $TotalAviso -gt 0) {
    Write-KiepSemaforo 'AMARELO' "Avisos encontrados. Revise os itens acima antes de prosseguir."
    Write-Host ''
    exit 0
} else {
    Write-KiepSemaforo 'VERDE' 'Nenhum segredo detectado. Seguro para commit.'
    Write-Host ''
    exit 0
}
