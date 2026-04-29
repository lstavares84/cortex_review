# Cortex Review — Guia de Configuração (PT)

> Criado por **Lucas S. Tavares** &nbsp;|&nbsp; [X @lstavares84](https://x.com/lstavares84) &nbsp;|&nbsp; [LinkedIn](https://www.linkedin.com/in/tavareslucas/) &nbsp;|&nbsp; [GitHub](https://github.com/lstavares84) &nbsp;|&nbsp; [☕ Buy me a coffee](https://buymeacoffee.com/lstavares84)

Este guia ensina como adaptar o Cortex Review para o **seu** perfil de leitura: seus temas de interesse, suas fontes de dados preferidas e suas chaves de API.

---

## Pré-requisitos

| Requisito | Versão mínima | Download |
|---|---|---|
| Python | 3.10 | https://python.org/downloads |
| PowerShell | 5.1 (já vem no Windows 10/11) | — |

Verifique sua versão de Python:
```powershell
python --version
```

---

## 1. Instalação

```powershell
# Clone ou extraia o projeto em uma pasta
cd cortex_review_v1_2

# Instale as dependências
.\scripts\instalar.ps1

# Com suporte a testes (opcional)
.\scripts\instalar.ps1 -Dev
```

O instalador cria o ambiente virtual `.venv`, instala pacotes e copia `.env.example` para `.env`.

---

## 2. Configurar suas chaves de API

Abra o arquivo `.env` em qualquer editor de texto e preencha:

### Claude (Anthropic) — obrigatório para curadoria com IA

```env
CHAVE_API_ANTHROPIC=sk-ant-api03-...
```

Obtenha em: https://console.anthropic.com/settings/keys

> **Sem esta chave** o sistema ainda funciona, mas usa apenas pontuação local sem análise do Claude.

### Google Books — recomendado para livros

```env
CHAVE_API_GOOGLE_BOOKS=AIzaSy...
```

Obtenha em: https://console.cloud.google.com → Ativar "Books API" → Criar credencial → API Key

> Sem a chave, o Google Books roda com quota anônima muito pequena (~10 req/dia).

### OpenAlex — recomendado para artigos científicos

```env
EMAIL_OPENALEX=seu-email@exemplo.com
```

O OpenAlex não exige chave, apenas um email válido para a Polite Pool (limite mais alto).

Chave paga (opcional, quota muito maior):
```env
CHAVE_API_OPENALEX=VmyzQ...
```

### Semantic Scholar — opcional

```env
CHAVE_API_SEMANTIC_SCHOLAR=...
ATIVAR_SEMANTIC_SCHOLAR=true
```

Obtenha em: https://www.semanticscholar.org/product/api

### DOAJ — opcional (artigos de acesso aberto)

```env
ATIVAR_DOAJ=true
```

Não exige chave de API.

---

## 3. Adaptar os temas de interesse

O arquivo `config/temas.yaml` define **o que o sistema vai buscar**. É aqui que você coloca seus interesses reais.

### Estrutura de um tema

```yaml
temas:
  - id: meu_tema_unico          # identificador interno (sem espaços)
    rotulo_pt: Meu tema aqui    # nome que aparece no painel
    prioridade: nucleo          # nucleo | alavanca | comando | expansao | criativo
    categorias: ["livros", "artigos"]   # o que buscar
    consultas_en:               # termos de busca em inglês
      - industrial project management
      - EPC contract management
    consultas_pt:               # termos de busca em português
      - gestão de projetos industriais
      - contratos EPC
```

### Prioridades disponíveis

| Prioridade | Uso recomendado |
|---|---|
| `nucleo` | Área principal de atuação (maior peso no filtro local) |
| `alavanca` | Tecnologias e ferramentas que ampliam a área núcleo |
| `comando` | Liderança, decisão, gestão de pessoas |
| `expansao` | Áreas adjacentes de interesse |
| `criativo` | Ficção, reflexão, leitura fora do eixo principal |

### Exemplo: trocar para área de saúde e biotecnologia

```yaml
temas:
  - id: clinica_hospitalar
    rotulo_pt: Gestão clínica e hospitalar
    prioridade: nucleo
    categorias: ["livros", "artigos"]
    consultas_en:
      - hospital management
      - clinical operations
      - healthcare quality management
      - patient safety
    consultas_pt:
      - gestão hospitalar
      - qualidade em saúde
      - segurança do paciente

  - id: biotecnologia_pesquisa
    rotulo_pt: Biotecnologia e pesquisa clínica
    prioridade: alavanca
    categorias: ["artigos"]
    consultas_en:
      - clinical trial management
      - biotech research operations
      - regulatory affairs pharma
```

### Regra sobre ficção

No topo do `temas.yaml`, a seção `estrategia_classificacao` define o filtro de ficção:

```yaml
estrategia_classificacao:
  incluir_hard_scifi: true   # permite ficção científica técnica
  penalizar_ou_ignorar:
    - romance comum
    - fantasia sem base cientifica
    - autoajuda generica
```

Ajuste esta lista conforme seu critério.

---

## 4. Configurar sua biblioteca Kindle (opcional)

O sistema compara cada resultado com o que você já tem no Kindle para evitar recomendar o que você já leu.

### Como exportar sua lista do Kindle

1. Acesse https://read.amazon.com/kindle-library
2. Selecione tudo com `Ctrl+A`
3. Copie (`Ctrl+C`) e cole em um arquivo `.txt`
4. Salve como `biblioteca/livros_kindle.txt`

Configure o caminho no `.env`:
```env
CAMINHO_BIBLIOTECA_KINDLE=biblioteca/livros_kindle.txt
```

---

## 5. Configurar envio por email (opcional)

O sistema pode enviar o relatório TXT por email ao final de cada execução.

```env
ENVIO_EMAIL_ATIVADO=true
SERVIDOR_SMTP=smtp.gmail.com
PORTA_SMTP=465
USUARIO_EMAIL=seu-email@gmail.com
SENHA_APP_EMAIL=xxxx xxxx xxxx xxxx   # app password do Google
EMAIL_REMETENTE=seu-email@gmail.com
EMAIL_DESTINATARIO=seu-email@gmail.com
```

Para criar um app password do Gmail:
1. Habilite verificação em duas etapas em https://myaccount.google.com/security
2. Acesse https://myaccount.google.com/apppasswords
3. Crie uma senha para "Cortex Review"
4. Cole no campo `SENHA_APP_EMAIL`

Teste:
```powershell
.\scripts\testar_email.ps1
```

---

## 6. Ajustar pontuação mínima e limites

```env
PONTUACAO_LOCAL_MINIMA=55       # descarta antes do Claude
PONTUACAO_HAIKU_MINIMA=65       # descarta na triagem Haiku
PONTUACAO_SONNET_MINIMA=80      # só vai ao Sonnet se >= este valor
PONTUACAO_FINAL_MINIMA_RELATORIO=75   # entra no relatório e painel
MAX_RESULTADOS_POR_FONTE=20     # resultados por consulta por fonte
MAX_RESUMOS_COMPLETOS=15        # resumos longos apenas para os melhores
```

Abaixe `PONTUACAO_LOCAL_MINIMA` para capturar mais itens. Suba para economizar em Claude.

---

## 7. Primeira execução

### Opção A — Duplo clique (recomendado)

Dê duplo clique no arquivo `INICIAR.bat` na raiz do projeto.

O sistema detecta automaticamente se é a primeira execução ou uma atualização semanal.

### Opção B — Terminal

```powershell
# Primeira varredura (cobre os últimos 2 anos)
.\scripts\executar_primeira_varredura_rapida.ps1

# Execuções semanais seguintes
.\scripts\executar_semanal.ps1
```

---

## 8. Agendar execução automática semanal

```powershell
.\scripts\agendar_semanal.ps1
```

Cria uma tarefa no Agendador do Windows para rodar todo domingo às 8h.

---

## 9. Ver resultados

O painel HTML é aberto automaticamente ao final de cada execução.

Para abrir manualmente:
```
dados/painel/cortex_review.html
```

O relatório TXT fica em:
```
dados/relatorios_txt/
```

---

## Estrutura do projeto

```
.
├── INICIAR.bat                  ← duplo clique para rodar
├── .env                         ← suas chaves e configurações
├── config/temas.yaml            ← seus temas de interesse
├── biblioteca/livros_kindle.txt ← sua lista Kindle
├── prompts/                     ← prompts do Claude
├── dados/
│   ├── banco/                   ← banco SQLite (histórico)
│   ├── logs/                    ← logs de execução
│   ├── painel/                  ← painel HTML interativo
│   └── relatorios_txt/          ← relatórios TXT
└── src/cortex_review/           ← código-fonte
```

---

## Perguntas frequentes

**Posso rodar sem chave do Claude?**
Sim. O sistema usa pontuação local e você ainda vê os resultados no painel. Só não terá resumos em português nem análise de relevância pelo Claude.

**Quanto custa rodar com Claude?**
Uma execução típica (100–200 candidatos) gasta menos de US$ 0,10 com Haiku + Sonnet. A primeira varredura (2 anos) pode custar US$ 0,50–1,00 dependendo do volume.

**O sistema coleta conteúdo pirata?**
Não. Coleta metadados (título, autor, DOI, link) de bases abertas como OpenAlex, Crossref, arXiv e Open Library. Nenhum conteúdo é baixado.

**Como resetar o banco e começar do zero?**
Delete `dados/banco/cortex_review.db` e `dados/falhas_fontes/`. Rode `INICIAR.bat` novamente.

---

> Curtiu? Considere apoiar o projeto: [buymeacoffee.com/lstavares84](https://buymeacoffee.com/lstavares84)
