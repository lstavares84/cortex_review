# Pré-checks do Cortex Review

O Cortex Review executa validações antes da coleta. Falhas críticas no ambiente abortam; falhas em fontes específicas apenas as desativam para a execução atual.

## O que é testado

### Ambiente local

- existência do `.env` (crítico)
- pastas de relatório, logs, lotes e banco (crítico)
- acesso ao SQLite (crítico)
- presença da biblioteca Kindle (informativo — sistema segue sem ela)

### Claude

- presença da variável `CHAVE_API_ANTHROPIC`
- token counting com Sonnet
- token counting com Haiku
- prompt caching, se ativado

Se Claude falhar por chave, crédito, billing, permissão ou limite, o sistema **segue em modo local** e o relatório registra `motivo_claude_nao_executado` explicitamente (sem `None` silencioso).

### APIs externas

- Google Books, Open Library
- OpenAlex, Crossref
- arXiv
- Semantic Scholar (se ativado)
- DOAJ (se ativado)

Se uma fonte falhar e `PRECHECK_DESATIVAR_FONTE_COM_FALHA=true`, ela fica fora da execução atual mas continua nas próximas.

### Email (opcional)

Quando `PRECHECK_TESTAR_EMAIL=true`, o pré-check faz login SMTP real (sem enviar mensagem). Sem isso, só valida configuração.

## Rodar manualmente

```powershell
.\scripts\precheck.ps1
```

## Configurações

```env
RODAR_PRECHECK_ANTES_DA_COLETA=true
PRECHECK_TIMEOUT=10
PRECHECK_DESATIVAR_FONTE_COM_FALHA=true
PRECHECK_TESTAR_EMAIL=false
```
