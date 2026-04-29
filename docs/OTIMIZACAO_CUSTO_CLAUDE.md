# Otimização de custo da API Claude

A v1.1 aplica as seguintes otimizações em ordem do barato para o caro:

## 1. Cache pré-Claude (positivo E negativo)

Antes de chamar o Claude, o sistema verifica no SQLite se o item já foi analisado.

Chave usada:

```text
DOI > ISBN > URL > título normalizado > título + autor + ano
```

A v1.1 cacheia **vereditos negativos também** (era o vetor #1 de custo desperdiçado em v1.0). Vereditos positivos não expiram; negativos respeitam `CACHE_DESCARTADOS_DIAS` (padrão 120).

## 2. Deduplicação antes do LLM

Itens duplicados são removidos antes de qualquer chamada ao Claude.

## 3. Filtro local contextual reforçado

`claims` só pontua positivo se houver contexto contratual/construção. `insurance claims`, `medical claims` e `pharmaceutical claims` são penalizados.

Penalidades médicas (tumor, cancer, pharmaceutical) **só se aplicam fora de contexto industrial/contratual** — para evitar atropelar trabalhos de risco/decisão que usam esses termos por analogia.

## 4. Sonnet seletivo

```text
MAX_ITENS_SONNET=0          # 0 = sem teto, filtra por pontuação
PONTUACAO_SONNET_MINIMA=80
PONTUACAO_HAIKU_MINIMA=65
```

## 5. Resumo completo só para itens muito relevantes

```text
PONTUACAO_MINIMA_RESUMO_COMPLETO=85
MAX_RESUMOS_COMPLETOS=15
```

## 6. Triagem Haiku em lote maior

```text
USAR_TRIAGEM_EM_LOTE=true
TAMANHO_LOTE_TRIAGEM=20      # padrão era 8 em v1.0
```

## 7. Prompt caching via SDK oficial

```text
USAR_PROMPT_CACHE=true
```

A v1.1 usa `anthropic` SDK (prompt caching GA, sem header beta obsoleto). Cliente HTTP cru permanece como fallback.

## 8. Retry+backoff no Claude

`ClienteClaude` agora tem `max_tentativas` (padrão 4) com backoff exponencial e respeito a `Retry-After`. Em v1.0, qualquer 429 derrubava o lote inteiro.

## 9. Teto duro de chamadas Sonnet

```text
MAX_CHAMADAS_SONNET_DURO=0   # 0 = ilimitado; >0 = aborta Sonnet ao atingir
```

Para uso semanal você pode definir, por exemplo, `MAX_CHAMADAS_SONNET_DURO=80` — itens excedentes vão para fallback local com aviso explícito no log.

## 10. Token counting (desligado por padrão)

```text
USAR_TOKEN_COUNTING=false
```

Em v1.0, fazia uma chamada de count_tokens por candidato Sonnet (≈ +50% de requisições) só para um corte raríssimo de truncagem. Em v1.1 o resumo já é truncado a 1500 chars antes da chamada — o token counting virou opcional.

## 11. Batch API opcional

Quando `USAR_BATCH_API=true`, o pipeline também grava um arquivo JSONL pronto para envio manual via Batch API (50% de desconto). O fluxo síncrono continua ativo; o batch é insumo paralelo.

```text
USAR_BATCH_API=false
PASTA_LOTES=dados/lotes
```

## 12. Visibilidade de custo

A linha `obs` registrada em `execucoes` traz: `chamadas_claude`, `status_claude`, `motivo_claude_nao_executado`, `cache_reaproveitado`, `chamadas_evitadas_cache`, `teto_sonnet_atingido`, `claude_desativado`. O retorno do pipeline tem os mesmos campos.
