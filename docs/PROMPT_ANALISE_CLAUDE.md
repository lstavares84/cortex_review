Você é um revisor técnico sênior de software, arquitetura de dados, automação com LLMs e curadoria de conhecimento.

Quero que você analise o projeto abaixo como se fosse uma revisão pré-publicação para GitHub e também como se fosse um produto que eu vou usar semanalmente.

# 1. Nome do sistema

Cortex Review v1.0

# 2. Objetivo do sistema

O Cortex Review é um sistema local, em Python, para monitorar lançamentos de livros e artigos científicos em temas estratégicos para mim.

A dor que ele resolve é a sobrecarga de informação. Eu quero acompanhar novidades de alta qualidade, mas sem depender de recomendação aleatória de Amazon, redes sociais, newsletters ou agregadores.

O sistema deve coletar, filtrar, classificar, resumir e registrar itens novos de conhecimento.

Ele deve responder:

"Isso merece meu tempo de leitura agora?"

# 3. Perfil do usuário

O sistema foi criado para um usuário com interesse em:

- gestão de projetos industriais complexos
- CAPEX
- contratos industriais
- EPC
- FIDIC
- claims, pleitos e anti-pleitos
- dispute resolution
- delay analysis
- contract administration
- risk allocation
- change orders
- gestão de portfólio
- PMO
- governança executiva
- planejamento e controle
- engenharia, suprimentos e campo
- comissionamento e start-up
- BIM, 4D, 5D e gêmeos digitais
- inteligência artificial aplicada ao trabalho técnico
- data-driven project management
- estatística, decisão e sistemas complexos
- liderança técnica
- finanças comportamentais
- mercado de ações
- futuro, tecnologia e humanidade
- hard-scifi tecnicamente consistente

O usuário também tem uma biblioteca Kindle própria, usada como referência para evitar redundância.

# 4. Fontes de dados

O sistema usa APIs públicas e fontes externas:

## Livros

- Google Books
- Open Library

## Artigos científicos

- OpenAlex
- Crossref
- arXiv
- Semantic Scholar, opcional
- DOAJ, opcional

O sistema deve separar fontes por categoria.
Não faz sentido consultar arXiv, Crossref ou OpenAlex para categoria "livros".
Não faz sentido consultar Google Books para artigos científicos.

# 5. Fluxo ideal

O fluxo esperado é:

```text
Pré-check do ambiente
↓
Pré-check do Claude
↓
Pré-check das APIs externas
↓
Separação de fontes aprovadas
↓
Coleta bruta
↓
Tratamento automático de 429, DNS, timeout e 5xx
↓
Salvamento de pendências se uma tentativa falhar
↓
Normalização e deduplicação
↓
Filtro local por relevância
↓
Comparação com biblioteca Kindle
↓
Consulta ao cache de curadoria
↓
Triagem Haiku em lote, se necessário
↓
Curadoria Sonnet para itens relevantes
↓
Resumo completo apenas para itens prioritários
↓
Registro de recomendados, monitorados e descartados
↓
Relatório TXT
↓
Painel HTML
↓
Envio por email
↓
Log SQLite para evitar repetição
```

# 6. Pré-checks esperados

O sistema deve validar antes da coleta:

## Ambiente local

- existência do `.env`
- pastas de logs
- pastas de relatórios
- pasta de banco
- pasta de lotes
- acesso ao SQLite
- existência da biblioteca Kindle, se configurada

## Claude

- existência de `CHAVE_API_ANTHROPIC`
- acesso ao modelo rápido
- acesso ao modelo final
- token counting
- prompt caching, se ativado

Se Claude falhar por chave inválida, falta de crédito, billing, permissão, DNS ou timeout, o sistema não deve morrer.
Ele deve registrar o motivo e seguir com fallback local.

## APIs externas

- Google Books
- Open Library
- OpenAlex
- Crossref
- arXiv
- Semantic Scholar, se ativado
- DOAJ, se ativado

Se uma fonte falhar, ela deve ser desativada apenas na execução atual ou colocada em cooldown.
As outras fontes devem continuar.

# 7. Resiliência esperada

O sistema deve lidar automaticamente com:

- HTTP 429 Too Many Requests
- DNS failure
- timeout
- conexão interrompida
- HTTP 500
- HTTP 502
- HTTP 503
- HTTP 504
- sequência de erros por fonte

Para isso, foram implementados:

- retry automático
- backoff progressivo
- jitter
- circuit breaker por fonte
- cooldown temporário
- salvamento de pendências
- reprocessamento automático de pendências na próxima execução
- mascaramento de chaves em logs

As pendências ficam em:

```text
dados/falhas_fontes/pendencias.json
```

Os eventos ficam em:

```text
dados/falhas_fontes/eventos_fontes.jsonl
```

# 8. Banco de dados

O sistema usa SQLite.

O banco deve guardar:

- itens coletados
- itens descartados
- itens monitorados
- itens recomendados
- status de curadoria
- hash de deduplicação
- DOI
- ISBN
- URL
- título
- autores
- data de publicação
- idioma
- categoria
- fonte
- tema
- pontuação local
- pontuação final
- motivo local
- motivo do LLM
- aplicação prática
- lacuna preenchida
- status Kindle
- título Kindle relacionado
- motivo da relação com Kindle
- status LLM
- modelo usado
- versão do prompt
- erros de LLM
- tentativas
- status de exibição no relatório

# 9. Deduplicação esperada

A deduplicação deve impedir chamadas inúteis ao Claude.

Ordem de deduplicação desejada:

1. DOI
2. ISBN
3. URL normalizada
4. título normalizado exato
5. título normalizado sem subtítulo
6. título + autor + ano

O sistema deve impedir casos em que o mesmo título vai duas vezes ao Sonnet.

# 10. Curadoria esperada

O sistema não deve limitar o número final de recomendações por quantidade fixa.

A regra correta é:

- todo item relevante deve aparecer
- o limite deve ser por nota mínima e aderência ao perfil
- se houver 6 itens relevantes, entram 6
- se houver 80 itens relevantes, entram 80
- o que pode ser limitado é o resumo completo, não a recomendação

A curadoria deve separar:

## Recomendado

Item com alta aderência ao perfil.

## Monitorar

Item interessante, mas que ainda não merece prioridade.

## Descartado

Item fora de escopo, genérico, redundante ou já existente na biblioteca Kindle.

# 11. Regras de relevância

O sistema deve priorizar:

- EPC
- FIDIC
- contract administration
- claims
- anti-claims
- delay analysis
- dispute resolution
- risk allocation
- change orders
- project controls
- CAPEX governance
- industrial project management
- BIM aplicado à execução
- IA aplicada à gestão ou engenharia
- analytics aplicado à tomada de decisão
- portfólio e PMO
- liderança técnica
- hard-scifi com base técnica forte

O sistema deve penalizar:

- tecnologia pura sem aplicação em gestão, decisão, engenharia, indústria, produtividade ou hard-scifi
- saúde, medicina e claims médicos fora de contexto
- education genérico
- library science genérico
- marketing básico
- idiomas
- autoajuda rasa
- ficção científica genérica
- fantasia
- romance espacial
- space opera sem densidade técnica

# 12. Uso do Claude

O Claude deve ser usado com economia.

A arquitetura desejada é:

```text
filtro local forte
↓
cache pré-Claude
↓
Haiku em lote para triagem
↓
Sonnet para curadoria final
↓
resumo completo apenas para os principais
```

O sistema deve registrar claramente:

- se Claude foi executado
- se Claude não foi executado
- por que Claude não foi executado
- se houve fallback local
- quantas chamadas foram feitas
- quantos itens foram avaliados pelo Sonnet
- quantos itens ficaram só em curadoria local

Nunca deve acontecer:

```text
Candidatos Sonnet: 96
chamadas_claude: 0
claude_desativado: None
```

Se isso acontecer, o sistema deve registrar uma causa explícita.

# 13. Relatório TXT

O relatório TXT deve mostrar:

- título
- autores
- data de publicação
- fonte
- categoria
- idioma
- link
- DOI ou ISBN
- tema
- nota local
- nota final
- prioridade
- status LLM
- status Kindle
- título Kindle relacionado, se houver
- motivo de relevância
- aplicação prática
- lacuna que preenche
- motivo para ler agora
- perguntas que o item ajuda a responder

# 14. Painel HTML

O painel HTML deve ser útil para decisão de leitura.

Deve ter filtros no topo, incluindo:

- TODOS
- Recomendados
- Monitorar
- Descartados
- Livros
- Artigos
- Português
- Inglês
- Contratos
- CAPEX
- IA, dados e BIM
- Hard-scifi
- Flag Kindle

Cada cartão deve mostrar:

- título
- autores
- data de publicação
- fonte
- categoria
- idioma
- nota local
- nota final
- prioridade
- status LLM
- status Kindle
- título Kindle relacionado
- DOI
- ISBN
- link
- motivo
- aplicação prática
- justificativa de descarte, quando houver

# 15. Email

O sistema envia relatório TXT por Gmail SMTP.

Configuração esperada:

```env
ENVIO_EMAIL_ATIVADO=true
SERVIDOR_SMTP=smtp.gmail.com
PORTA_SMTP=465
USUARIO_EMAIL=
SENHA_APP_EMAIL=
EMAIL_REMETENTE=
EMAIL_DESTINATARIO=
```

O sistema deve limpar espaços invisíveis na senha de app, especialmente `\xa0`.

# 16. Segurança

O sistema nunca deve versionar:

- `.env`
- banco SQLite
- logs
- relatórios
- exportações CSV
- arquivos com API keys

O `.gitignore` deve bloquear esses arquivos.

O sistema deve mascarar chaves em logs, especialmente:

- Google Books API key
- Anthropic API key
- Gmail app password

# 17. O que quero que você analise

Analise o projeto com foco em:

1. bugs prováveis
2. falhas de arquitetura
3. risco de custo alto com Claude
4. risco de perda de dados
5. risco de duplicidade
6. risco de curadoria ruim
7. risco de o sistema parecer funcionar sem usar Claude
8. robustez contra 429 e DNS
9. qualidade do pré-check
10. qualidade do fallback local
11. qualidade da deduplicação
12. qualidade do painel HTML
13. qualidade do relatório TXT
14. clareza do README
15. segurança antes de subir no GitHub

# 18. O que eu espero da sua resposta

Quero uma revisão rigorosa.

Organize assim:

## 1. Veredito geral

Diga se o sistema está pronto para GitHub ou não.

## 2. Riscos críticos

Liste riscos que podem quebrar o sistema ou causar resultado enganoso.

## 3. Bugs prováveis no código

Aponte arquivos e funções prováveis.

## 4. Melhorias de arquitetura

Sugira mudanças estruturais.

## 5. Melhorias de curadoria

Diga como melhorar a qualidade da seleção.

## 6. Melhorias de custo Claude

Diga como reduzir custo sem perder qualidade.

## 7. Melhorias de resiliência

Diga como lidar melhor com 429, DNS, timeout e APIs instáveis.

## 8. Melhorias de segurança

Diga o que verificar antes do GitHub.

## 9. Melhorias no painel HTML

Diga como tornar o painel mais útil.

## 10. Plano de ação

Divida em:

- correções obrigatórias antes do GitHub
- melhorias pós-GitHub
- melhorias futuras

# 19. Critério de qualidade

Não aceite respostas genéricas.

Aponte falhas concretas.
Sugira correções práticas.
Se algo estiver bom, diga por quê.
Se algo estiver fraco, diga claramente.
Se faltar informação, diga exatamente o que precisa ser inspecionado.
