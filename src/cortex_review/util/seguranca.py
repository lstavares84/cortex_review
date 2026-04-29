from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlencode, urlparse, urlunparse, parse_qsl


_PADROES_SEGREDOS = [
    (re.compile(r"(?P<chave>(?:[?&])(?:key|api_key|apikey|access_token|token|mailto)=)[^&\s\"']+", re.IGNORECASE), r"\g<chave>***"),
    (re.compile(r"(?P<chave>x-api-key['\"]?\s*[:=]\s*['\"]?)[A-Za-z0-9_\-]+", re.IGNORECASE), r"\g<chave>***"),
    (re.compile(r"(?P<chave>authorization['\"]?\s*[:=]\s*['\"]?)(?:bearer\s+)?[A-Za-z0-9_\-\.]+", re.IGNORECASE), r"\g<chave>Bearer ***"),
    (re.compile(r"(?P<chave>bearer\s+)[A-Za-z0-9_\-\.]+", re.IGNORECASE), r"\g<chave>***"),
    (re.compile(r"(?P<chave>CHAVE_API_[A-Z_]+\s*=\s*)[^\s]+"), r"\g<chave>***"),
    (re.compile(r"(?P<chave>SENHA_APP_EMAIL\s*=\s*)[^\s]+"), r"\g<chave>***"),
    (re.compile(r"AIza[A-Za-z0-9_\-]{20,}"), "AIza***"),
    (re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}"), "sk-ant-***"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\b"), "eyJ***"),
    (re.compile(r"\b[a-z]{4}\s+[a-z]{4}\s+[a-z]{4}\s+[a-z]{4}\b", re.IGNORECASE), "**** **** **** ****"),
]


_QUERY_SENSIVEIS = {"key", "api_key", "apikey", "access_token", "token", "mailto", "email"}


def mascarar_segredos(texto: str) -> str:
    """Aplica todas as máscaras conhecidas. Idempotente."""
    if not texto:
        return texto
    saida = texto
    for padrao, substituicao in _PADROES_SEGREDOS:
        saida = padrao.sub(substituicao, saida)
    return saida


def sanitizar_url(url: str | None) -> str | None:
    """Remove parâmetros sensíveis (key, token, mailto) da query string."""
    if not url:
        return url
    try:
        parsed = urlparse(url)
        if not parsed.query:
            return url
        pares = [(chave, valor) for chave, valor in parse_qsl(parsed.query, keep_blank_values=True) if chave.lower() not in _QUERY_SENSIVEIS]
        nova_query = urlencode(pares)
        return urlunparse(parsed._replace(query=nova_query))
    except Exception:
        return url


def sanitizar_estrutura(valor: Any) -> Any:
    """Percorre dict/list e sanitiza qualquer string que pareça URL ou contenha segredo."""
    if isinstance(valor, dict):
        return {chave: sanitizar_estrutura(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [sanitizar_estrutura(item) for item in valor]
    if isinstance(valor, str):
        if valor.startswith(("http://", "https://")):
            return mascarar_segredos(sanitizar_url(valor) or valor)
        return mascarar_segredos(valor)
    return valor
