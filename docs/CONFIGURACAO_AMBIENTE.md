# Configuração do ambiente

## Pré-requisitos

- Python 3.10+ (testado em 3.10, 3.11, 3.12).
- PowerShell (Windows) ou shell equivalente.

## Instalação

```powershell
.\scripts\instalar.ps1            # produção
.\scripts\instalar.ps1 -Dev       # com pytest
```

O script cria `.venv`, instala dependências, faz `pip install -e .` e copia `.env.example` para `.env` se ainda não existir.

## Variáveis de ambiente principais

| Variável | Padrão | Função |
|---|---|---|
| `CHAVE_API_ANTHROPIC` | (vazio) | Chave do Claude. Sem ela, roda em fallback local. |
| `MODELO_CLAUDE_RAPIDO` | `claude-haiku-4-5` | Modelo de triagem em lote. |
| `MODELO_CLAUDE_FINAL` | `claude-sonnet-4-6` | Modelo de decisão e resumo completo. |
| `USAR_PROMPT_CACHE` | `true` | Liga prompt caching no SDK oficial. |
| `USAR_TOKEN_COUNTING` | `false` | Desligado por padrão (custo extra sem benefício prático em v1.1). |
| `TAMANHO_LOTE_TRIAGEM` | `20` | Itens por chamada Haiku. |
| `MAX_ITENS_SONNET` | `0` | 0 = sem limite (filtra por pontuação). |
| `MAX_RESUMOS_COMPLETOS` | `15` | Cap de resumos completos. |
| `PONTUACAO_MINIMA_RESUMO_COMPLETO` | `85` | Só resume itens muito relevantes. |
| `MAX_CHAMADAS_SONNET_DURO` | `0` | 0 = sem teto. >0 = aborta Sonnet ao atingir o teto. |
| `CACHE_DESCARTADOS_DIAS` | `120` | TTL do cache de vereditos negativos. |
| `VERSAO_PROMPT` | `2026-04-26-v1.1` | Mudança aqui invalida o cache (use ao editar prompts). |
| `GERAR_PAINEL_NO_PIPELINE` | `true` | Gera HTML ao final da execução. |
| `PAINEL_PAGINACAO` | `60` | Itens por página no painel. |
| `FONTE_MAX_TENTATIVAS_PENDENCIA` | `10` | Pendências são abandonadas após N tentativas. |
| `TIMEOUT_SMTP` | `30` | Segundos para login/envio SMTP. |

## Estrutura de pastas gerada

```
dados/
├── banco/cortex_review.db          # SQLite com itens, execuções, cache
├── logs/cortex_review.log          # log unificado
├── relatorios_txt/                 # TXTs por execução
├── exportacoes_csv/                # mantém últimos 8 CSVs
├── painel/cortex_review.html       # painel reescrito a cada execução
├── lotes/                          # arquivos JSONL para Batch API (opcional)
└── falhas_fontes/
    ├── pendencias.json             # tentativas a reprocessar
    ├── estado_fontes.json          # cooldown persistido entre execuções
    └── eventos_fontes.jsonl        # auditoria (rotaciona acima de 5 MiB)
```

## Email Gmail

1. Habilite verificação em duas etapas.
2. Crie um app password em <https://myaccount.google.com/apppasswords>.
3. Cole no `SENHA_APP_EMAIL` (espaços e NBSP são removidos automaticamente).
4. Teste com `.\scripts\testar_email.ps1`.
