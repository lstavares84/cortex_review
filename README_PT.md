# Cortex Review v1.0

> Criado por **Lucas S. Tavares** &nbsp;|&nbsp; [X @lstavares84](https://x.com/lstavares84) &nbsp;|&nbsp; [LinkedIn](https://www.linkedin.com/in/tavareslucas/) &nbsp;|&nbsp; [GitHub](https://github.com/lstavares84) &nbsp;|&nbsp; [☕ Buy me a coffee](https://buymeacoffee.com/lstavares84)

**Cortex Review** é um sistema local de curadoria inteligente de livros e artigos científicos.  
Ele coleta, filtra, analisa com Claude e entrega um painel HTML interativo com os itens que realmente merecem o seu tempo.

---

## O problema que resolve

Há conteúdo demais, recomendação demais e tempo de menos.

O Cortex Review responde uma única pergunta:

> **Isso merece meu tempo de leitura agora?**

---

## O que o sistema faz

```
Coleta bruta por tema (Google Books, Open Library, OpenAlex, Crossref, arXiv, Semantic Scholar, DOAJ)
     ↓
Pré-check do ambiente, do Claude e das APIs externas
     ↓
Normalização e deduplicação (DOI, ISBN, URL, título)
     ↓
Filtro local por pontuação de relevância
     ↓
Comparação com sua biblioteca Kindle
     ↓
Triagem rápida com Claude Haiku (em lotes)
     ↓
Decisão final com Claude Sonnet (apenas finalistas)
     ↓
Painel HTML interativo + relatório TXT + envio por email
     ↓
SQLite com histórico, cache e anti-repetição
```

---

## Pré-requisitos

| Requisito | Versão mínima | Link |
|---|---|---|
| Python | 3.10 | https://python.org/downloads |
| PowerShell | 5.1 (já vem no Windows 10/11) | — |

Verifique sua versão de Python:
```powershell
python --version
```

---

## Instalação rápida

```powershell
# Clone ou extraia o projeto
cd cortex_review_v1_0

# Instale as dependências (cria .venv e copia .env.example → .env)
.\scripts\instalar.ps1

# Com suporte a testes (opcional)
.\scripts\instalar.ps1 -Dev
```

---

## Chaves de API

Abra o arquivo `.env` em qualquer editor de texto e preencha as chaves abaixo.

> ⚠️ **Instruções verificadas em: Abril de 2026.**  
> O processo de obtenção de cada chave pode mudar ao longo do tempo por conta de atualizações nas plataformas. Consulte a documentação oficial se as etapas não corresponderem ao que você vê no site.

---

### 🔑 Anthropic (Claude) — obrigatório para curadoria com IA

```env
CHAVE_API_ANTHROPIC=sk-ant-api03-...
```

**Como obter (Abril 2026):**

1. Acesse [https://console.anthropic.com](https://console.anthropic.com) e crie uma conta (ou faça login)
2. No menu lateral, clique em **API Keys**
3. Clique em **Create Key**
4. Dê um nome (ex: `cortex-review`) e copie a chave gerada
5. Cole no campo `CHAVE_API_ANTHROPIC=` do arquivo `.env`
6. Adicione créditos em **Billing** para habilitar chamadas à API

> Sem esta chave, o sistema funciona em modo local (pontuação automática sem análise do Claude).  
> Uma execução típica (100–200 candidatos) custa menos de **US$ 0,10**.  
> A primeira varredura completa (2 anos de histórico) custa entre **US$ 0,50 e US$ 1,00**.

---

### 🔑 Google Books — recomendado para busca de livros

```env
CHAVE_API_GOOGLE_BOOKS=AIzaSy...
```

**Como obter (Abril 2026):**

1. Acesse [https://console.cloud.google.com](https://console.cloud.google.com) e faça login com sua conta Google
2. Crie um projeto (ou selecione um existente) no seletor no topo da página
3. No menu lateral, vá em **APIs e Serviços → Biblioteca**
4. Pesquise por **Books API** e clique em **Ativar**
5. Vá em **APIs e Serviços → Credenciais → Criar Credencial → Chave de API**
6. Copie a chave gerada e cole no campo `CHAVE_API_GOOGLE_BOOKS=` do `.env`

> Sem a chave, o Google Books roda com a cota anônima (~10 requisições por dia), o que limita bastante a coleta de livros.

---

### 🔑 OpenAlex — recomendado para artigos científicos

O OpenAlex **não exige chave de API**. Basta informar um email válido para entrar na "Polite Pool" (limite de acesso mais alto):

```env
EMAIL_OPENALEX=seu-email@exemplo.com
```

Se quiser a cota máxima (acesso comercial/institucional), adquira uma chave paga em [https://openalex.org](https://openalex.org) e informe:

```env
CHAVE_API_OPENALEX=VmyzQ...
```

---

### 🔑 Semantic Scholar — opcional

```env
CHAVE_API_SEMANTIC_SCHOLAR=...
ATIVAR_SEMANTIC_SCHOLAR=true
```

**Como obter (Abril 2026):**

1. Acesse [https://www.semanticscholar.org/product/api](https://www.semanticscholar.org/product/api)
2. Clique em **Get API Key** e preencha o formulário de solicitação
3. Aguarde aprovação por email (geralmente em alguns dias)
4. Cole a chave no campo `CHAVE_API_SEMANTIC_SCHOLAR=`

> Sem a chave, o Semantic Scholar funciona com cota anônima reduzida. Desative com `ATIVAR_SEMANTIC_SCHOLAR=false` se não quiser usar esta fonte.

---

### 🔑 Gmail App Password — para envio de relatório por email

O sistema pode enviar o relatório TXT por email ao final de cada execução.

```env
ENVIO_EMAIL_ATIVADO=true
SERVIDOR_SMTP=smtp.gmail.com
PORTA_SMTP=465
USUARIO_EMAIL=seu-email@gmail.com
SENHA_APP_EMAIL=xxxx xxxx xxxx xxxx
EMAIL_REMETENTE=seu-email@gmail.com
EMAIL_DESTINATARIO=seu-email@gmail.com
```

**Como criar o App Password no Gmail (Abril 2026):**

1. Habilite a verificação em duas etapas em [https://myaccount.google.com/security](https://myaccount.google.com/security)
2. Na mesma página, clique em **Senhas de app** (ou acesse diretamente: [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords))
3. Clique em **Criar** (ou no ícone de +)
4. Dê um nome (ex: `cortex-review`) e clique em **Criar**
5. Copie a senha de 16 caracteres exibida e cole no campo `SENHA_APP_EMAIL=` (com ou sem espaços)

> Se `Senhas de app` não aparecer no menu, verifique se a verificação em duas etapas está ativa na sua conta.  
> Para outros provedores SMTP (Outlook, Yahoo, etc.), consulte a documentação do serviço para obter as configurações equivalentes.

Teste o envio antes de usar em produção:
```powershell
.\scripts\testar_email.ps1
```

---

### Fontes que não precisam de chave

| Fonte | Ativar com |
|---|---|
| Open Library | `ATIVAR_OPEN_LIBRARY=true` (padrão) |
| Crossref | `ATIVAR_CROSSREF=true` (padrão) |
| arXiv | `ATIVAR_ARXIV=true` (padrão) |
| DOAJ | `ATIVAR_DOAJ=true` (desativado por padrão) |

---

## Configurar seus temas de interesse

Edite `config/temas.yaml` para definir o que o sistema vai buscar.

```yaml
temas:
  - id: meu_tema
    rotulo_pt: Meu tema aqui
    prioridade: nucleo          # nucleo | alavanca | comando | expansao | criativo
    categorias: ["livros", "artigos"]
    consultas_en:
      - my search term in english
    consultas_pt:
      - meu termo de busca em português
```

---

## Configurar sua biblioteca Kindle (opcional)

O sistema compara resultados com o que você já tem no Kindle para evitar recomendar livros repetidos.

**Como exportar sua lista:**

1. Acesse [https://read.amazon.com/kindle-library](https://read.amazon.com/kindle-library)
2. Selecione tudo com `Ctrl+A`
3. Copie (`Ctrl+C`) e cole em um arquivo `.txt`
4. Salve como `biblioteca/livros_kindle.txt`

```env
CAMINHO_BIBLIOTECA_KINDLE=biblioteca/livros_kindle.txt
```

---

## Primeira execução

```powershell
# Opção rápida (recomendada para começar)
.\scripts\executar_primeira_varredura_rapida.ps1

# Sem Claude (para testar coleta e banco sem custo)
.\scripts\executar_primeira_varredura_rapida_sem_llm.ps1

# Execuções semanais seguintes
.\scripts\executar_semanal.ps1
```

Ou dê duplo clique em `start_here.bat` na raiz do projeto.

---

## Agendar execução automática semanal

```powershell
.\scripts\agendar_semanal.ps1
```

Cria uma tarefa no Agendador do Windows (toda segunda-feira às 07:30).

---

## Ver resultados

Painel HTML:
```
dados/painel/cortex_review.html
```

Relatório TXT:
```
dados/relatorios_txt/
```

---

## Monitorar e depurar

```powershell
.\scripts\status.ps1             # log ao vivo
.\scripts\status_pendencias.ps1  # fontes com falha
.\scripts\precheck.ps1           # pré-check isolado
.\scripts\testar.ps1             # suite de testes
```

---

## Segurança

- **Nunca** suba o arquivo `.env` para o GitHub
- O `.gitignore` bloqueia: `.env`, banco SQLite, logs, relatórios, painel, biblioteca Kindle
- Segredos nos logs são mascarados automaticamente (chaves Anthropic, Google, JWT, Gmail app passwords)
- Antes de qualquer commit, rode o scan de segredos:

```powershell
.\scripts\scan_secrets.ps1
```

---

## Estrutura do projeto

```
.
├── start_here.bat               ← duplo clique para rodar
├── .env                         ← suas chaves (NÃO versionar)
├── .env.example                 ← modelo sem segredos
├── config/temas.yaml            ← seus temas de interesse
├── biblioteca/                  ← sua lista Kindle (NÃO versionar)
├── prompts/                     ← prompts do Claude (personalizáveis)
├── dados/
│   ├── banco/                   ← banco SQLite (NÃO versionar)
│   ├── logs/                    ← logs de execução (NÃO versionar)
│   ├── painel/                  ← painel HTML gerado
│   └── relatorios_txt/          ← relatórios gerados
└── src/cortex_review/           ← código-fonte
```

---

## Perguntas frequentes

**Posso rodar sem chave do Claude?**  
Sim. O sistema usa pontuação local e você ainda vê os resultados no painel. Não haverá resumos em português nem análise de relevância pelo Claude.

**Quanto custa rodar com Claude?**  
Uma execução típica (100–200 candidatos) gasta menos de **US$ 0,10** com Haiku + Sonnet. A primeira varredura (2 anos) pode custar **US$ 0,50–1,00** dependendo do volume.

**O sistema coleta conteúdo pirata?**  
Não. Coleta apenas metadados (título, autor, DOI, link) de bases abertas. Nenhum conteúdo é baixado.

**Como resetar e começar do zero?**  
Delete `dados/banco/cortex_review.db` e `dados/falhas_fontes/`. Rode `start_here.bat` ou o script de primeira varredura novamente.

**O sistema funciona fora do Windows?**  
O código Python é multiplataforma, mas os scripts de conveniência (`.ps1`, `.bat`) são específicos para Windows. Em Linux/macOS, ative o `.venv` manualmente e rode `python -m cortex_review.executar`.

---

> Curtiu o projeto? Considere apoiar: [buymeacoffee.com/lstavares84](https://buymeacoffee.com/lstavares84)
