# Cortex Review — Setup Guide (EN)

> Created by **Lucas S. Tavares** &nbsp;|&nbsp; [X @lstavares84](https://x.com/lstavares84) &nbsp;|&nbsp; [LinkedIn](https://www.linkedin.com/in/tavareslucas/) &nbsp;|&nbsp; [GitHub](https://github.com/lstavares84) &nbsp;|&nbsp; [☕ Buy me a coffee](https://buymeacoffee.com/lstavares84)

This guide shows you how to adapt Cortex Review to **your** reading profile: your topics of interest, preferred data sources, and API keys.

---

## Prerequisites

| Requirement | Minimum version | Download |
|---|---|---|
| Python | 3.10 | https://python.org/downloads |
| PowerShell | 5.1 (built into Windows 10/11) | — |

Check your Python version:
```powershell
python --version
```

---

## 1. Installation

```powershell
# Clone or extract the project into a folder
cd cortex_review_v1_2

# Install dependencies
.\scripts\instalar.ps1

# With test support (optional)
.\scripts\instalar.ps1 -Dev
```

The installer creates the `.venv` virtual environment, installs packages, and copies `.env.example` to `.env`.

---

## 2. Configure your API keys

Open the `.env` file in any text editor and fill in:

### Claude (Anthropic) — required for AI-powered curation

```env
CHAVE_API_ANTHROPIC=sk-ant-api03-...
```

Get your key at: https://console.anthropic.com/settings/keys

> **Without this key** the system still works, using only local scoring without Claude analysis.

### Google Books — recommended for books

```env
CHAVE_API_GOOGLE_BOOKS=AIzaSy...
```

Get it at: https://console.cloud.google.com → Enable "Books API" → Create credential → API Key

> Without the key, Google Books runs on a very small anonymous quota (~10 req/day).

### OpenAlex — recommended for academic articles

```env
EMAIL_OPENALEX=your-email@example.com
```

OpenAlex doesn't require a key, just a valid email for the Polite Pool (higher rate limits).

Paid key (optional, much larger quota):
```env
CHAVE_API_OPENALEX=VmyzQ...
```

### Semantic Scholar — optional

```env
CHAVE_API_SEMANTIC_SCHOLAR=...
ATIVAR_SEMANTIC_SCHOLAR=true
```

Get it at: https://www.semanticscholar.org/product/api

### DOAJ — optional (open access articles)

```env
ATIVAR_DOAJ=true
```

No API key required.

---

## 3. Define your topics of interest

The file `config/temas.yaml` defines **what the system searches for**. This is where you put your actual areas of interest.

### Structure of a topic

```yaml
temas:
  - id: my_unique_topic          # internal identifier (no spaces)
    rotulo_pt: My topic label    # label shown in the panel
    prioridade: nucleo           # nucleo | alavanca | comando | expansao | criativo
    categorias: ["livros", "artigos"]   # what to search for
    consultas_en:                # English search terms
      - industrial project management
      - EPC contract management
    consultas_pt:                # Portuguese search terms (optional)
      - gestão de projetos industriais
```

### Priority levels

| Priority | Recommended use |
|---|---|
| `nucleo` | Your main area of expertise (highest weight in local filter) |
| `alavanca` | Technologies and tools that amplify your core area |
| `comando` | Leadership, decision-making, people management |
| `expansao` | Adjacent areas of interest |
| `criativo` | Fiction, reflection, reading outside your main axis |

### Example: switching to software engineering and AI

```yaml
temas:
  - id: software_engineering
    rotulo_pt: Software Engineering & Architecture
    prioridade: nucleo
    categorias: ["livros", "artigos"]
    consultas_en:
      - software architecture design
      - distributed systems engineering
      - platform engineering
      - site reliability engineering
      - software quality metrics
    consultas_pt:
      - arquitetura de software
      - engenharia de plataforma

  - id: ai_ml_engineering
    rotulo_pt: AI/ML Engineering
    prioridade: alavanca
    categorias: ["livros", "artigos"]
    consultas_en:
      - machine learning engineering
      - LLM application development
      - AI system design
      - MLOps production systems
      - AI agents autonomous systems
```

### Fiction policy

At the top of `temas.yaml`, the `estrategia_classificacao` section defines the fiction filter:

```yaml
estrategia_classificacao:
  incluir_hard_scifi: true   # allows technically grounded sci-fi
  penalizar_ou_ignorar:
    - romance comum
    - fantasia sem base cientifica
    - autoajuda generica
```

Adjust this list to match your reading preferences.

---

## 4. Configure your Kindle library (optional)

The system compares each result against what you already have on Kindle, so it won't recommend books you've already read.

### How to export your Kindle list

1. Go to https://read.amazon.com/kindle-library
2. Select all with `Ctrl+A`
3. Copy (`Ctrl+C`) and paste into a `.txt` file
4. Save as `biblioteca/livros_kindle.txt`

Set the path in `.env`:
```env
CAMINHO_BIBLIOTECA_KINDLE=biblioteca/livros_kindle.txt
```

---

## 5. Configure email sending (optional)

The system can email the TXT report at the end of each run.

```env
ENVIO_EMAIL_ATIVADO=true
SERVIDOR_SMTP=smtp.gmail.com
PORTA_SMTP=465
USUARIO_EMAIL=your-email@gmail.com
SENHA_APP_EMAIL=xxxx xxxx xxxx xxxx   # Google app password
EMAIL_REMETENTE=your-email@gmail.com
EMAIL_DESTINATARIO=your-email@gmail.com
```

To create a Gmail app password:
1. Enable two-step verification at https://myaccount.google.com/security
2. Go to https://myaccount.google.com/apppasswords
3. Create a password for "Cortex Review"
4. Paste it into `SENHA_APP_EMAIL`

Test it:
```powershell
.\scripts\testar_email.ps1
```

---

## 6. Tune scoring thresholds and limits

```env
PONTUACAO_LOCAL_MINIMA=55       # discards before Claude
PONTUACAO_HAIKU_MINIMA=65       # discards at Haiku triage
PONTUACAO_SONNET_MINIMA=80      # goes to Sonnet only if >= this
PONTUACAO_FINAL_MINIMA_RELATORIO=75   # appears in report and panel
MAX_RESULTADOS_POR_FONTE=20     # results per query per source
MAX_RESUMOS_COMPLETOS=15        # full summaries only for top items
```

Lower `PONTUACAO_LOCAL_MINIMA` to capture more items. Raise it to save on Claude costs.

---

## 7. First run

### Option A — Double-click (recommended)

Double-click `INICIAR.bat` in the project root.

The system automatically detects whether it's the first run (covers the last 2 years) or a weekly update.

### Option B — Terminal

```powershell
# First scan (covers the last 2 years)
.\scripts\executar_primeira_varredura_rapida.ps1

# Subsequent weekly runs
.\scripts\executar_semanal.ps1
```

---

## 8. Schedule automatic weekly runs

```powershell
.\scripts\agendar_semanal.ps1
```

Creates a Windows Task Scheduler job to run every Sunday at 8 AM.

---

## 9. View results

The HTML panel opens automatically at the end of each run.

To open manually:
```
dados/painel/cortex_review.html
```

TXT reports are saved to:
```
dados/relatorios_txt/
```

---

## Project structure

```
.
├── INICIAR.bat                  ← double-click to run
├── .env                         ← your keys and settings
├── config/temas.yaml            ← your topics of interest
├── biblioteca/livros_kindle.txt ← your Kindle list
├── prompts/                     ← Claude prompts
├── dados/
│   ├── banco/                   ← SQLite database (history)
│   ├── logs/                    ← execution logs
│   ├── painel/                  ← interactive HTML panel
│   └── relatorios_txt/          ← TXT reports
└── src/cortex_review/           ← source code
```

---

## FAQ

**Can I run it without a Claude key?**
Yes. The system uses local scoring and you can still see results in the panel. You just won't get Portuguese summaries or Claude relevance analysis.

**How much does running with Claude cost?**
A typical run (100–200 candidates) spends less than $0.10 with Haiku + Sonnet. The first 2-year scan may cost $0.50–1.00 depending on volume.

**Does the system download pirated content?**
No. It collects metadata (title, author, DOI, link) from open databases like OpenAlex, Crossref, arXiv, and Open Library. No content is downloaded.

**How do I reset the database and start fresh?**
Delete `dados/banco/cortex_review.db` and `dados/falhas_fontes/`. Run `INICIAR.bat` again.

**Can I run it on Linux/Mac?**
The Python code is cross-platform. The launcher scripts are PowerShell (Windows). On Linux/Mac, call `python -m cortex_review.executar --modo semanal --perfil rapido` directly after activating the virtualenv.

---

> Enjoying it? Consider supporting the project: [buymeacoffee.com/lstavares84](https://buymeacoffee.com/lstavares84)
