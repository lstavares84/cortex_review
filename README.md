# Cortex Review

> Criado por **Lucas S. Tavares** &nbsp;|&nbsp; [X @lstavares84](https://x.com/lstavares84) &nbsp;|&nbsp; [LinkedIn](https://www.linkedin.com/in/tavareslucas/) &nbsp;|&nbsp; [GitHub](https://github.com/lstavares84) &nbsp;|&nbsp; [☕ Buy me a coffee](https://buymeacoffee.com/lstavares84)

**Cortex Review** é um sistema local de curadoria inteligente de conhecimento.

Ele coleta livros e artigos científicos, filtra ruído, evita reanálise desnecessária pelo Claude, compara resultados com sua biblioteca Kindle, gera relatório TXT, painel HTML interativo e pode enviar o resultado por email.

## Dor que resolve

Existe conteúdo demais, recomendação demais e tempo de menos.

O Cortex Review tenta responder:

> Isso merece meu tempo de leitura agora?

## Arquitetura

```text
Pré-check do ambiente
↓
Pré-check do Claude
↓
Pré-check das APIs externas
↓
Coleta bruta pelas fontes aprovadas
↓
Tratamento automático de 429, DNS, timeout e 5xx (com retry, backoff, jitter)
↓
Salvamento de pendências para reprocessamento na próxima execução
↓
Normalização e deduplicação (DOI, ISBN, URL, título normalizado)
↓
Filtro local contextual (com bônus para autores frequentes da Kindle)
↓
Comparação com biblioteca Kindle
↓
Consulta ao cache (vereditos positivos E negativos)
↓
Haiku em lotes compactos (triagem)
↓
Sonnet apenas para finalistas (decisão)
↓
Resumo completo apenas para itens com pontuação >= PONTUACAO_MINIMA_RESUMO_COMPLETO
↓
Relatório TXT
↓
Painel HTML
↓
Envio por email
↓
SQLite com histórico, cache e anti-repetição
```

## Pré-checks incluídos

Antes de iniciar uma varredura, o sistema valida:

- arquivo `.env`
- pastas de saída
- banco SQLite
- biblioteca Kindle
- Claude API (token counting nos dois modelos + prompt cache)
- Google Books, Open Library, OpenAlex, Crossref, arXiv
- Semantic Scholar e DOAJ, se ativados
- configuração de email, se ativada e habilitada via `PRECHECK_TESTAR_EMAIL=true`

Se o Claude falhar, a execução continua em modo local.

Se uma fonte externa falhar no pré-check, ela é desativada apenas naquela execução.

## Otimizações de custo Claude

- cache pré-Claude por DOI, ISBN ou hash, **incluindo vereditos negativos** (com TTL configurável via `CACHE_DESCARTADOS_DIAS`)
- deduplicação antes do LLM
- filtro local contextual reforçado
- Haiku em lotes compactos (`TAMANHO_LOTE_TRIAGEM=20` por padrão)
- Sonnet apenas para finalistas
- resumo completo apenas para itens acima de `PONTUACAO_MINIMA_RESUMO_COMPLETO`
- prompt caching via SDK oficial (sem header beta obsoleto)
- retry+backoff automático no cliente Claude
- teto duro opcional de chamadas Sonnet (`MAX_CHAMADAS_SONNET_DURO`)
- registro explícito de billing/auth/rate limit

## Resiliência de fontes

O Cortex Review protege automaticamente contra:

- `429 Too Many Requests` (com respeito ao header `Retry-After`)
- falha DNS
- timeout
- erro 500, 502, 503 e 504
- sequência de erros na mesma fonte

As tentativas que falham após retry ficam salvas em:

```text
dados/falhas_fontes/pendencias.json
```

E são reprocessadas automaticamente na próxima execução, até `FONTE_MAX_TENTATIVAS_PENDENCIA` vezes.

O cooldown de cada fonte é persistido em:

```text
dados/falhas_fontes/estado_fontes.json
```

Para sobreviver entre execuções (uma fonte que entrou em cooldown de 6h não é reaberta na execução seguinte só porque o processo reiniciou).

## Painel HTML

O painel é gerado automaticamente ao final do pipeline (desabilitável via `GERAR_PAINEL_NO_PIPELINE=false` ou flag `--sem-painel`).

Inclui:

- filtros combináveis (categoria + idioma + tema simultâneos)
- ordenação por relevância, data de publicação, registro recente ou tema
- paginação configurável (`PAINEL_PAGINACAO`)
- ações "Marcar como lido" / "Ignorar" persistidas em `localStorage`
- detalhes de rastreabilidade abertos automaticamente para itens descartados ou ignorados
- persistência de filtros entre sessões

## Segurança

Nunca suba o arquivo `.env` para o GitHub. O `.gitignore` bloqueia:

- `.env` (e `.env.*`, exceto `.env.example`)
- bancos SQLite, logs, relatórios, painel, exportações CSV
- conteúdo de `biblioteca/` (a sua lista Kindle pessoal)
- `dados/falhas_fontes/` (eventos e pendências)

Segredos em logs são mascarados automaticamente (Google Books `key=`, `Authorization: Bearer ...`, `sk-ant-...`, `AIza...`, JWT, app passwords do Gmail). Os payloads brutos das fontes também são sanitizados antes de irem ao banco.

## Instalação rápida no Windows

```powershell
.\scripts\instalar.ps1            # produção
.\scripts\instalar.ps1 -Dev       # com pytest
```

## Rodar pré-check isolado

```powershell
.\scripts\precheck.ps1
```

## Primeira execução rápida

```powershell
.\scripts\executar_primeira_varredura_rapida.ps1
```

## Primeira execução sem Claude

```powershell
.\scripts\executar_primeira_varredura_rapida_sem_llm.ps1
```

## Rodar testes

```powershell
.\scripts\testar.ps1
```

## Guias de configuração

- [Guia completo em português](SETUP_PT.md) — temas, API keys, Kindle, email, primeira execução
- [Complete setup guide in English](SETUP_EN.md) — topics, API keys, Kindle, email, first run

## Documentação técnica

- [README em português](README_PT.md)
- [English README](README_EN.md)
- [Configuração](docs/CONFIGURACAO_AMBIENTE.md)
- [Pré-checks](docs/PRECHECKS.md)
- [Otimização de custo Claude](docs/OTIMIZACAO_CUSTO_CLAUDE.md)
- [Resiliência de fontes](docs/RESILIENCIA_FONTES.md)
- [Curadoria e painel](docs/CURADORIA_E_PAINEL.md)
- [Hard-scifi](docs/HARD_SCIFI.md)

## Ajustes de curadoria desta versão

- Fontes separadas por categoria: livros só em Google Books/Open Library; artigos só em bases acadêmicas.
- Crossref agora envia `language:en|pt` no filter (antes idioma era ignorado).
- Open Library usa `publish_year`/`publish_date` em vez de `first_publish_year`, captando novas edições.
- Recomendações sem limite fixo de quantidade final.
- `MAX_ITENS_SONNET=0` significa analisar todos os candidatos elegíveis.
- `MAX_FINALISTAS_POR_EXECUCAO=0` significa não cortar finalistas por volume.
- Deduplicação reforçada por DOI, ISBN, URL e título normalizado (Jaccard simétrico para reduzir falsos positivos).
- `Flag Kindle` mostra o título da biblioteca Kindle usado como referência.
- Painel HTML reformulado: filtros combináveis, ordenação, paginação, marcar como lido/ignorar.
- Maior peso para EPC, FIDIC, delay analysis, claims, dispute resolution e contract administration.
- Penalização para tecnologia pura sem conexão clara com gestão, decisão, engenharia, indústria ou hard-scifi.
- Penalidades médicas só se aplicam quando NÃO há contexto industrial/contratual.
- Bônus para autores frequentes detectados na sua biblioteca Kindle.
