# Changelog

## v1.1

Revisão pré-publicação. Corrige bugs críticos, reforça segurança e otimiza custo Claude.

### Correções

- **R1 — Reset silencioso do status do Claude.** `motivo_claude_nao_executado` e `status_claude_execucao` deixavam de refletir motivos como `--sem-llm` ou `sem_chave` por serem reescritos depois da detecção. O estado da execução foi extraído para `EstadoExecucao`.
- **R2 — Cache não respeitava vereditos negativos.** Itens reprovados pelo Claude voltavam ao Sonnet em todas as execuções. Agora o cache é honrado para vereditos positivos (sem TTL) e negativos (TTL configurável via `CACHE_DESCARTADOS_DIAS`, padrão 120 dias).
- **R3 — Open Library filtrava `first_publish_year`.** Captava só o ano da primeira edição, perdendo lançamentos novos de livros antigos. Agora considera `publish_year` + `publish_date`.
- **R4 — Crossref ignorava idioma.** O parâmetro `idioma` virava só rótulo no banco. Agora vira filtro real (`language:en|pt`).
- **R5/R6 — `ClienteClaude` sem retry.** Qualquer 429/5xx derrubava o lote inteiro. Cliente reescrito sobre o SDK oficial `anthropic`, com fallback HTTP cru, retry+backoff+jitter e respeito a `Retry-After`.

### Segurança

- `.env.example` sanitizado (sem email pessoal).
- `.gitignore` cobre `biblioteca/`, `dados/falhas_fontes/`, `dados/painel/`, `.env.*`, `.venv*/`.
- `SENHA_APP_EMAIL` agora é higienizada (remove `\xa0`, espaços, zero-width).
- Mascaramento de logs estendido: `Authorization: Bearer …`, JWT (`eyJ…`), app passwords Gmail (16 chars com espaços).
- `bruto_json` salvo no banco passa por `sanitizar_estrutura` (remove `key`, `mailto`, `token` de URLs).
- Timeout explícito em SMTP (`TIMEOUT_SMTP`).

### Curadoria e custo

- `TAMANHO_LOTE_TRIAGEM` padrão 8 → 20.
- Triagem Haiku recebe abstract de 1500 chars (era 900).
- Resumo completo só para itens com nota ≥ `PONTUACAO_MINIMA_RESUMO_COMPLETO` (padrão 85).
- `MAX_CHAMADAS_SONNET_DURO` opcional (teto de chamadas por execução).
- Removida chamada extra de `count_tokens` por candidato Sonnet (default `USAR_TOKEN_COUNTING=false`).
- Bibioteca Kindle: extração de **autores frequentes**, com bônus de +12 no filtro local.
- Filtro local: penalidades médicas só aplicam fora de contexto industrial/contratual.
- Dedup de Kindle usa Jaccard simétrico (menos falso positivo).

### Resiliência

- `SupervisorFontes` persiste cooldown entre execuções (`estado_fontes.json`).
- `FONTE_MAX_TENTATIVAS_PENDENCIA` evita pendências eternas.
- Eventos rotacionados acima de 5 MiB (mantém 5 históricos).
- `exportacoes_csv` mantém apenas 8 CSVs mais recentes.

### Painel

- Filtros agora **combináveis** (categoria + idioma + tema).
- Ordenação por relevância, data, registro recente, tema.
- Paginação configurável (`PAINEL_PAGINACAO`).
- Botões "Marcar como lido" / "Ignorar" persistidos em `localStorage`.
- Filtros e busca sobrevivem entre sessões.
- Detalhes de rastreabilidade abertos automaticamente para descartados/ignorados.
- Painel passa a ser gerado dentro do pipeline (controlável via `GERAR_PAINEL_NO_PIPELINE`).

### Testes e CI

- Suite passou de 2 → 50 testes (configuração, segurança, banco, cache, dedup, filtro local, biblioteca Kindle, Open Library, curadoria, resiliência com cooldown persistido).
- GitHub Actions configurado em `.github/workflows/ci.yml` (Python 3.10/3.11/3.12).

### Refactor

- `registrar_item_monitorado` → `persistir_item` (alias mantido temporariamente).
- `mascarar_segredos` movido para `cortex_review.util.seguranca`.
- `EstadoExecucao` concentra contadores e flags do pipeline.
- Helper `_processar_resultados_busca` deduplica o tratamento de coleta principal e reprocesso de pendências.

## v1.0

Primeira versão limpa para GitHub.

Inclui:

- Pré-check do ambiente, do Claude e das APIs externas.
- Separação de fontes por categoria.
- Google Books e Open Library para livros.
- OpenAlex, Crossref, arXiv, Semantic Scholar e DOAJ para artigos.
- Cache pré-Claude (apenas vereditos positivos).
- Deduplicação antes do Claude.
- Curadoria sem limite fixo de recomendações.
- Resumo completo apenas para top fixo.
- Rastreabilidade de recomendados, monitorados e descartados.
- Flag Kindle com título relacionado.
- Painel HTML com filtros exclusivos.
- Envio de relatório por email.
- Resiliência contra 429, DNS, timeout e 5xx.
- Pendências de coleta reprocessáveis.
- Mascaramento de chaves em logs.
