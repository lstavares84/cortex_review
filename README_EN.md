# Cortex Review v1.0

> Created by **Lucas S. Tavares** &nbsp;|&nbsp; [X @lstavares84](https://x.com/lstavares84) &nbsp;|&nbsp; [LinkedIn](https://www.linkedin.com/in/tavareslucas/) &nbsp;|&nbsp; [GitHub](https://github.com/lstavares84) &nbsp;|&nbsp; [☕ Buy me a coffee](https://buymeacoffee.com/lstavares84)

**Cortex Review** is a local intelligent curation system for books and scientific papers.  
It collects, filters, analyses with Claude, and delivers an interactive HTML dashboard showing only the items that truly deserve your reading time.

---

## The problem it solves

There is too much content, too many recommendations, and too little time.

Cortex Review answers one single question:

> **Does this deserve my reading time right now?**

---

## What the system does

```
Raw collection by topic (Google Books, Open Library, OpenAlex, Crossref, arXiv, Semantic Scholar, DOAJ)
     ↓
Pre-check: environment, Claude API, and external sources
     ↓
Normalisation and deduplication (DOI, ISBN, URL, title)
     ↓
Local relevance scoring filter
     ↓
Comparison with your Kindle library
     ↓
Fast triage with Claude Haiku (batched)
     ↓
Final decision with Claude Sonnet (finalists only)
     ↓
Interactive HTML dashboard + TXT report + email delivery
     ↓
SQLite with history, cache, and anti-repetition
```

---

## Requirements

| Requirement | Minimum version | Link |
|---|---|---|
| Python | 3.10 | https://python.org/downloads |
| PowerShell | 5.1 (built into Windows 10/11) | — |

Check your Python version:
```powershell
python --version
```

---

## Quick installation

```powershell
# Clone or extract the project
cd cortex_review_v1_0

# Install dependencies (creates .venv and copies .env.example → .env)
.\scripts\instalar.ps1

# With test support (optional)
.\scripts\instalar.ps1 -Dev
```

---

## API Keys

Open the `.env` file in any text editor and fill in the keys below.

> ⚠️ **Instructions verified as of: April 2026.**  
> The steps to obtain each API key may change over time due to platform updates. Please check the official documentation if the steps no longer match what you see on the site.

---

### 🔑 Anthropic (Claude) — required for AI-powered curation

```env
CHAVE_API_ANTHROPIC=sk-ant-api03-...
```

**How to get it (April 2026):**

1. Go to [https://console.anthropic.com](https://console.anthropic.com) and create an account (or sign in)
2. In the left sidebar, click **API Keys**
3. Click **Create Key**
4. Give it a name (e.g. `cortex-review`) and copy the generated key
5. Paste it into the `CHAVE_API_ANTHROPIC=` field in your `.env` file
6. Add credits under **Billing** to enable API calls

> Without this key, the system still works using only local scoring (no Claude analysis).  
> A typical run (100–200 candidates) costs less than **US$ 0.10**.  
> The first full scan (2 years of history) costs between **US$ 0.50 and US$ 1.00**.

---

### 🔑 Google Books — recommended for book searches

```env
CHAVE_API_GOOGLE_BOOKS=AIzaSy...
```

**How to get it (April 2026):**

1. Go to [https://console.cloud.google.com](https://console.cloud.google.com) and sign in with your Google account
2. Create a project (or select an existing one) using the project selector at the top of the page
3. In the left menu, go to **APIs & Services → Library**
4. Search for **Books API** and click **Enable**
5. Go to **APIs & Services → Credentials → Create Credentials → API Key**
6. Copy the generated key and paste it into `CHAVE_API_GOOGLE_BOOKS=` in your `.env`

> Without the key, Google Books runs on the anonymous quota (~10 requests/day), which severely limits book collection.

---

### 🔑 OpenAlex — recommended for scientific papers

OpenAlex **does not require an API key**. Simply provide a valid email to join the "Polite Pool" (higher rate limits):

```env
EMAIL_OPENALEX=your-email@example.com
```

If you need maximum quota (commercial/institutional access), get a paid key at [https://openalex.org](https://openalex.org):

```env
CHAVE_API_OPENALEX=VmyzQ...
```

---

### 🔑 Semantic Scholar — optional

```env
CHAVE_API_SEMANTIC_SCHOLAR=...
ATIVAR_SEMANTIC_SCHOLAR=true
```

**How to get it (April 2026):**

1. Go to [https://www.semanticscholar.org/product/api](https://www.semanticscholar.org/product/api)
2. Click **Get API Key** and fill in the application form
3. Wait for email approval (usually within a few days)
4. Paste the key into `CHAVE_API_SEMANTIC_SCHOLAR=`

> Without the key, Semantic Scholar works with a reduced anonymous quota. Disable with `ATIVAR_SEMANTIC_SCHOLAR=false` if you don't want this source.

---

### 🔑 Gmail App Password — for email report delivery

The system can send the TXT report by email at the end of each run.

```env
ENVIO_EMAIL_ATIVADO=true
SERVIDOR_SMTP=smtp.gmail.com
PORTA_SMTP=465
USUARIO_EMAIL=your-email@gmail.com
SENHA_APP_EMAIL=xxxx xxxx xxxx xxxx
EMAIL_REMETENTE=your-email@gmail.com
EMAIL_DESTINATARIO=your-email@gmail.com
```

**How to create a Gmail App Password (April 2026):**

1. Enable two-step verification at [https://myaccount.google.com/security](https://myaccount.google.com/security)
2. On the same page, click **App passwords** (or go directly to [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords))
3. Click **Create** (or the + icon)
4. Give it a name (e.g. `cortex-review`) and click **Create**
5. Copy the 16-character password shown and paste it into `SENHA_APP_EMAIL=` (with or without spaces)

> If **App passwords** doesn't appear in the menu, make sure two-step verification is enabled on your account.  
> For other SMTP providers (Outlook, Yahoo, etc.), check the service's documentation for equivalent settings.

Test before using in production:
```powershell
.\scripts\testar_email.ps1
```

---

### Sources that require no API key

| Source | Enable with |
|---|---|
| Open Library | `ATIVAR_OPEN_LIBRARY=true` (default) |
| Crossref | `ATIVAR_CROSSREF=true` (default) |
| arXiv | `ATIVAR_ARXIV=true` (default) |
| DOAJ | `ATIVAR_DOAJ=true` (disabled by default) |

---

## Configure your topics of interest

Edit `config/temas.yaml` to define what the system will search for.

```yaml
temas:
  - id: my_topic
    rotulo_pt: My topic label
    prioridade: nucleo          # nucleo | alavanca | comando | expansao | criativo
    categorias: ["livros", "artigos"]
    consultas_en:
      - my search term in english
    consultas_pt:
      - meu termo de busca em português
```

---

## Set up your Kindle library (optional)

The system compares results with books you already own on Kindle to avoid recommending duplicates.

**How to export your Kindle list:**

1. Go to [https://read.amazon.com/kindle-library](https://read.amazon.com/kindle-library)
2. Select all with `Ctrl+A`
3. Copy (`Ctrl+C`) and paste into a `.txt` file
4. Save as `biblioteca/livros_kindle.txt`

```env
CAMINHO_BIBLIOTECA_KINDLE=biblioteca/livros_kindle.txt
```

---

## First run

```powershell
# Quick scan (recommended to start)
.\scripts\executar_primeira_varredura_rapida.ps1

# Without Claude (to test collection and database at zero cost)
.\scripts\executar_primeira_varredura_rapida_sem_llm.ps1

# Subsequent weekly runs
.\scripts\executar_semanal.ps1
```

Or double-click `start_here.bat` in the project root.

---

## Schedule automatic weekly runs

```powershell
.\scripts\agendar_semanal.ps1
```

Creates a Windows Task Scheduler task (every Monday at 07:30).

---

## View results

HTML dashboard:
```
dados/painel/cortex_review.html
```

TXT report:
```
dados/relatorios_txt/
```

---

## Monitor and debug

```powershell
.\scripts\status.ps1             # live log stream
.\scripts\status_pendencias.ps1  # failed sources
.\scripts\precheck.ps1           # isolated pre-check
.\scripts\testar.ps1             # test suite
```

---

## Security

- **Never** commit the `.env` file to GitHub
- `.gitignore` blocks: `.env`, SQLite database, logs, reports, dashboard, Kindle library
- Secrets in logs are automatically masked (Anthropic keys, Google keys, JWT, Gmail app passwords)
- Before any commit, run the secret scanner:

```powershell
.\scripts\scan_secrets.ps1
```

---

## Project structure

```
.
├── start_here.bat               ← double-click to run
├── .env                         ← your keys (DO NOT commit)
├── .env.example                 ← template with no secrets
├── config/temas.yaml            ← your topics of interest
├── biblioteca/                  ← your Kindle list (DO NOT commit)
├── prompts/                     ← Claude prompts (customisable)
├── dados/
│   ├── banco/                   ← SQLite database (DO NOT commit)
│   ├── logs/                    ← run logs (DO NOT commit)
│   ├── painel/                  ← generated HTML dashboard
│   └── relatorios_txt/          ← generated reports
└── src/cortex_review/           ← source code
```

---

## FAQ

**Can I run without a Claude API key?**  
Yes. The system uses local scoring and you still see results on the dashboard. There will be no Portuguese summaries or Claude relevance analysis.

**How much does it cost to run with Claude?**  
A typical run (100–200 candidates) costs less than **US$ 0.10** using Haiku + Sonnet. The first full scan (2 years) can cost **US$ 0.50–1.00** depending on volume.

**Does the system download pirated content?**  
No. It only collects metadata (title, author, DOI, link) from open databases. No content files are downloaded.

**How do I reset and start from scratch?**  
Delete `dados/banco/cortex_review.db` and `dados/falhas_fontes/`. Run `start_here.bat` or the first-scan script again.

**Does the system work outside Windows?**  
The Python code is cross-platform, but the convenience scripts (`.ps1`, `.bat`) are Windows-specific. On Linux/macOS, activate `.venv` manually and run `python -m cortex_review.executar`.

---

> Enjoying the project? Consider supporting it: [buymeacoffee.com/lstavares84](https://buymeacoffee.com/lstavares84)
