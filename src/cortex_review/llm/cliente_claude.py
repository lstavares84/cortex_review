from __future__ import annotations

import json
import logging
import random
import re
import time
from typing import Any

try:
    import anthropic
    from anthropic import Anthropic
    _SDK_DISPONIVEL = True
except Exception:
    anthropic = None
    Anthropic = None
    _SDK_DISPONIVEL = False

import requests


class ClaudeIndisponivel(Exception):
    """Sinaliza que o Claude não está utilizável agora.
    Causas típicas: chave inválida, falta de crédito, billing, permissão, rate limit prolongado."""


class ClaudeErroTransitorio(Exception):
    """Erro temporário que justifica retry: timeout, 5xx, conexão. Não é exposto fora desta classe."""


_RETRY_STATUS = {429, 500, 502, 503, 504, 529}
_FATAL_STATUS = {400, 401, 402, 403, 404}


class ClienteClaude:
    """Cliente para a API de mensagens da Anthropic.

    Usa o SDK oficial quando disponível (recomendado, prompt caching GA, retries,
    melhor tratamento de erros). Mantém fallback HTTP cru por requests para o caso
    do ambiente não ter o SDK instalado.
    """

    def __init__(
        self,
        chave_api: str,
        timeout: int = 90,
        usar_prompt_cache: bool = True,
        usar_token_counting: bool = False,
        max_tentativas: int = 4,
        backoff_inicial: float = 4.0,
        backoff_maximo: float = 90.0,
    ) -> None:
        self.chave_api = chave_api
        self.timeout = timeout
        self.usar_prompt_cache = usar_prompt_cache
        self.usar_token_counting = usar_token_counting
        self.max_tentativas = max(1, max_tentativas)
        self.backoff_inicial = backoff_inicial
        self.backoff_maximo = backoff_maximo
        self._sdk = Anthropic(api_key=chave_api, timeout=timeout, max_retries=0) if _SDK_DISPONIVEL else None

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def contar_tokens(self, modelo: str, prompt_sistema: str, carga_usuario: dict[str, Any]) -> int | None:
        if not self.usar_token_counting:
            return None
        return self._executar(
            "count_tokens",
            self._chamar_count_tokens_sdk,
            self._chamar_count_tokens_http,
            modelo,
            prompt_sistema,
            carga_usuario,
        )

    def chamar_json(
        self,
        modelo: str,
        prompt_sistema: str,
        carga_usuario: dict[str, Any],
        max_tokens: int = 700,
    ) -> dict[str, Any]:
        texto = self._executar(
            "messages",
            self._chamar_messages_sdk,
            self._chamar_messages_http,
            modelo,
            prompt_sistema,
            carga_usuario,
            max_tokens,
        )
        return _extrair_json(texto)

    # ------------------------------------------------------------------
    # Engine de retry comum a SDK e HTTP cru
    # ------------------------------------------------------------------
    def _executar(self, rotulo: str, sdk_fn, http_fn, *args):
        tentativa = 0
        while True:
            tentativa += 1
            try:
                if self._sdk is not None:
                    return sdk_fn(*args)
                return http_fn(*args)
            except ClaudeIndisponivel:
                raise
            except ClaudeErroTransitorio as erro:
                if tentativa >= self.max_tentativas:
                    raise ClaudeIndisponivel(f"Claude indisponível em {rotulo} após {tentativa} tentativas: {erro}") from erro
                espera = self._calcular_espera(tentativa, getattr(erro, "retry_after", None))
                logging.warning(
                    "[CLAUDE] erro transitório em %s (tent=%s/%s). Aguardando %.1fs. erro=%s",
                    rotulo, tentativa, self.max_tentativas, espera, erro,
                )
                time.sleep(espera)
            except Exception as erro:
                if tentativa >= self.max_tentativas:
                    raise
                espera = self._calcular_espera(tentativa, None)
                logging.warning(
                    "[CLAUDE] erro inesperado em %s (tent=%s/%s). Aguardando %.1fs. erro=%s",
                    rotulo, tentativa, self.max_tentativas, espera, erro,
                )
                time.sleep(espera)

    def _calcular_espera(self, tentativa: int, retry_after: float | None) -> float:
        if retry_after and retry_after > 0:
            base = min(self.backoff_maximo, float(retry_after))
        else:
            base = min(self.backoff_maximo, self.backoff_inicial * (2 ** (tentativa - 1)))
        jitter = random.uniform(0, min(1.5, base * 0.15))
        return base + jitter

    # ------------------------------------------------------------------
    # Caminho SDK
    # ------------------------------------------------------------------
    def _system_payload(self, prompt_sistema: str):
        if not self.usar_prompt_cache:
            return prompt_sistema
        return [{"type": "text", "text": prompt_sistema, "cache_control": {"type": "ephemeral"}}]

    def _chamar_count_tokens_sdk(self, modelo: str, prompt_sistema: str, carga_usuario: dict[str, Any]) -> int | None:
        try:
            resposta = self._sdk.messages.count_tokens(
                model=modelo,
                system=self._system_payload(prompt_sistema),
                messages=[{"role": "user", "content": json.dumps(carga_usuario, ensure_ascii=False)}],
            )
        except Exception as erro:
            self._raise_classificado_sdk(erro)
        return getattr(resposta, "input_tokens", None)

    def _chamar_messages_sdk(
        self, modelo: str, prompt_sistema: str, carga_usuario: dict[str, Any], max_tokens: int
    ) -> str:
        try:
            resposta = self._sdk.messages.create(
                model=modelo,
                max_tokens=max_tokens,
                temperature=0.2,
                system=self._system_payload(prompt_sistema),
                messages=[{"role": "user", "content": json.dumps(carga_usuario, ensure_ascii=False)}],
            )
        except Exception as erro:
            self._raise_classificado_sdk(erro)
        texto = ""
        for bloco in getattr(resposta, "content", []) or []:
            if getattr(bloco, "type", None) == "text":
                texto += getattr(bloco, "text", "")
        return texto

    def _raise_classificado_sdk(self, erro: Exception):
        if anthropic is None:
            raise ClaudeErroTransitorio(str(erro)) from erro
        if isinstance(erro, getattr(anthropic, "APIStatusError", Exception)):
            status = getattr(erro, "status_code", None)
            retry_after = None
            try:
                ra = getattr(erro, "response", None)
                if ra is not None:
                    retry_after_header = ra.headers.get("retry-after")
                    if retry_after_header:
                        retry_after = float(retry_after_header)
            except Exception:
                retry_after = None
            if status in _FATAL_STATUS:
                raise ClaudeIndisponivel(f"HTTP {status}: {str(erro)[:300]}") from erro
            if status in _RETRY_STATUS:
                exc = ClaudeErroTransitorio(f"HTTP {status}: {str(erro)[:300]}")
                exc.retry_after = retry_after
                raise exc from erro
        if isinstance(erro, getattr(anthropic, "APIConnectionError", Exception)) or isinstance(
            erro, getattr(anthropic, "APITimeoutError", Exception)
        ):
            raise ClaudeErroTransitorio(str(erro)) from erro
        raise ClaudeErroTransitorio(str(erro)) from erro

    # ------------------------------------------------------------------
    # Caminho HTTP cru (fallback se SDK ausente)
    # ------------------------------------------------------------------
    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self.chave_api,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _chamar_count_tokens_http(self, modelo: str, prompt_sistema: str, carga_usuario: dict[str, Any]) -> int | None:
        corpo = {
            "model": modelo,
            "system": self._system_payload(prompt_sistema),
            "messages": [{"role": "user", "content": json.dumps(carga_usuario, ensure_ascii=False)}],
        }
        return self._http_post("https://api.anthropic.com/v1/messages/count_tokens", corpo).get("input_tokens")

    def _chamar_messages_http(
        self, modelo: str, prompt_sistema: str, carga_usuario: dict[str, Any], max_tokens: int
    ) -> str:
        corpo = {
            "model": modelo,
            "max_tokens": max_tokens,
            "temperature": 0.2,
            "system": self._system_payload(prompt_sistema),
            "messages": [{"role": "user", "content": json.dumps(carga_usuario, ensure_ascii=False)}],
        }
        dados = self._http_post("https://api.anthropic.com/v1/messages", corpo)
        texto = ""
        for bloco in dados.get("content", []) or []:
            if bloco.get("type") == "text":
                texto += bloco.get("text", "")
        return texto

    def _http_post(self, url: str, corpo: dict) -> dict:
        try:
            resposta = requests.post(url, headers=self._headers(), json=corpo, timeout=self.timeout)
        except requests.RequestException as erro:
            raise ClaudeErroTransitorio(str(erro)) from erro

        status = resposta.status_code
        if status in _FATAL_STATUS:
            raise ClaudeIndisponivel(f"HTTP {status}: {resposta.text[:300]}")
        if status in _RETRY_STATUS:
            exc = ClaudeErroTransitorio(f"HTTP {status}: {resposta.text[:300]}")
            ra = resposta.headers.get("retry-after")
            try:
                exc.retry_after = float(ra) if ra else None
            except ValueError:
                exc.retry_after = None
            raise exc

        try:
            resposta.raise_for_status()
        except requests.HTTPError as erro:
            raise ClaudeErroTransitorio(str(erro)) from erro
        return resposta.json()


def _extrair_json(texto: str) -> dict[str, Any]:
    if not texto:
        raise ValueError("Resposta vazia do Claude.")
    texto_limpo = texto.strip()
    if texto_limpo.startswith("```"):
        texto_limpo = re.sub(r"^```(?:json)?\s*", "", texto_limpo, flags=re.IGNORECASE)
        texto_limpo = re.sub(r"```\s*$", "", texto_limpo)
    try:
        return json.loads(texto_limpo)
    except Exception:
        inicio = texto_limpo.find("{")
        if inicio == -1:
            raise
        profundidade = 0
        for indice in range(inicio, len(texto_limpo)):
            caractere = texto_limpo[indice]
            if caractere == "{":
                profundidade += 1
            elif caractere == "}":
                profundidade -= 1
                if profundidade == 0:
                    return json.loads(texto_limpo[inicio:indice + 1])
        raise
