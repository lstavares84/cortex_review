# Curadoria, rastreabilidade e painel

A v1.1 usa curadoria por **relevância mínima**, não por limite fixo de quantidade final.

## Regra principal

```text
Se o item for relevante o suficiente, ele entra.
Se houver 6 itens relevantes, entram 6.
Se houver 45 itens relevantes, entram 45.
```

## Limites com valor zero

```env
MAX_ITENS_SONNET=0
MAX_FINALISTAS_POR_EXECUCAO=0
MAX_CHAMADAS_SONNET_DURO=0
```

Valor `0` significa **sem limite fixo**.

## O que continua limitado

O **resumo completo** é o único caro suficiente para merecer dois cortes:

```env
PONTUACAO_MINIMA_RESUMO_COMPLETO=85   # só itens muito relevantes
MAX_RESUMOS_COMPLETOS=15              # cap absoluto
```

Itens fora dessa faixa recebem resumo curto vindo da decisão Sonnet, ou resumo local se o Claude não estiver disponível.

## Rastreabilidade

Cada cartão do painel HTML mostra:

- data de publicação
- fonte / categoria / idioma informado
- alfabeto do título (alerta para cirílico)
- tema
- nota final + nota local separadas
- status LLM (`sonnet_decisao_ok`, `cache:descartado_haiku`, `fallback_local`...)
- DOI, ISBN, link
- Flag Kindle + título Kindle relacionado
- motivo de relevância, aplicação prática, lacuna
- justificativa de descarte (se houver)
- erro LLM (se houver)
- badges para `Lido` / `Ignorado` / `Hard-scifi` / `Kindle`

## Painel

### Filtros combináveis (v1.1)

Em vez de filtros exclusivos (1 botão por vez), agora você combina:

- **exibição**: TODOS / Recomendados / Monitorar / Descartados / Lidos
- **categoria**: Livros / Artigos
- **idioma**: Português / Inglês
- **tema**: Contratos / IA-Dados-BIM / CAPEX / Hard-scifi / Flag Kindle

Exemplo: "Recomendados em PT sobre Contratos" agora é uma combinação válida.

### Ordenação

- Relevância (padrão)
- Data de publicação
- Registro recente (quando o Cortex viu pela primeira vez)
- Tema

### Paginação

```env
PAINEL_PAGINACAO=60
```

### Ações persistidas

Botões "Marcar como lido" e "Ignorar" persistem em `localStorage` (não tocam no banco). Itens ignorados desaparecem dos filtros principais até serem desmarcados.

### Persistência de filtros

Filtros, busca e ordenação sobrevivem entre sessões via `localStorage`.

### Geração

```env
GERAR_PAINEL_NO_PIPELINE=true
```

O painel é regerado a cada execução. Para gerar manualmente:

```powershell
python -m cortex_review.painel
```
