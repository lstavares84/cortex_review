# Resiliência das fontes externas

O Cortex Review protege automaticamente contra:

- erro 429 Too Many Requests (com respeito ao header `Retry-After`)
- falhas temporárias de DNS
- timeouts
- erros 500, 502, 503 e 504
- sequência de erros na mesma fonte
- perda de tentativas de coleta

## Como funciona

### 1. Retentativas com backoff e jitter

Cada cliente de fonte usa `get_json_com_retry` / `get_text_com_retry` com backoff exponencial. 429 respeita `Retry-After`.

### 2. Circuit breaker por fonte

Se uma fonte falhar em sequência, ela entra em cooldown temporário (`FONTE_COOLDOWN_SEGUNDOS`).

### 3. Cooldown persistido entre execuções (v1.1)

O estado de cooldown vive em:

```text
dados/falhas_fontes/estado_fontes.json
```

Antes (v1.0) o cooldown era só em memória — se você reiniciasse o processo, a fonte voltava a ser martelada antes do tempo. Agora o cooldown sobrevive entre execuções.

### 4. Pendências salvas e reprocessadas

Se uma tentativa esgota as retentativas, vira pendência em:

```text
dados/falhas_fontes/pendencias.json
```

No início da execução seguinte, o Cortex tenta reprocessar pendências elegíveis (proxima_tentativa_em ≤ agora). Após `FONTE_MAX_TENTATIVAS_PENDENCIA` falhas (padrão 10), a pendência é descartada com log para evitar acumular eternamente.

### 5. Log estruturado e rotacionado

Eventos vão para:

```text
dados/falhas_fontes/eventos_fontes.jsonl
```

Quando o arquivo ultrapassa 5 MiB, ele rotaciona (mantendo até 5 históricos).

### 6. Segurança

Mensagens de erro passam por `mascarar_segredos` antes de irem ao log: cobre `key=`, `Authorization: Bearer …`, `sk-ant-…`, `AIza…`, JWT (`eyJ…`) e app passwords do Gmail.

## Variáveis de ambiente

```env
FONTE_LIMITE_ERROS_CONSECUTIVOS=3
FONTE_COOLDOWN_SEGUNDOS=180
FONTE_REPROCESSAR_PENDENCIAS=true
FONTE_MAX_TENTATIVAS_PENDENCIA=10
```

## Comandos úteis

```powershell
.\scripts\status_pendencias.ps1
.\scripts\precheck.ps1
```

## Recomendação

Se sua chave do Google Books, OpenAlex ou Anthropic apareceu em logs/prints/screenshots, rotacione essa chave no painel do respectivo provedor. O `mascarar_segredos` cobre o que sobe em logs do Cortex, mas não cobre vazamentos externos ao sistema.
