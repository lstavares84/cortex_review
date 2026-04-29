from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date, datetime, timedelta
from typing import Iterable


def limpar_markup(valor: str | None) -> str:
    if not valor:
        return ""
    valor = re.sub(r"<[^>]+>", " ", valor)
    valor = valor.replace("&amp;", "&")
    return re.sub(r"\s+", " ", valor).strip()


def normalizar_texto(valor: str | None) -> str:
    if not valor:
        return ""
    valor = limpar_markup(valor).lower().strip()
    valor = unicodedata.normalize("NFKD", valor)
    valor = "".join(c for c in valor if not unicodedata.combining(c))
    valor = re.sub(r"[^\w\s]", " ", valor, flags=re.UNICODE)
    valor = re.sub(r"\s+", " ", valor)
    return valor.strip()


def normalizar_titulo_dedup(valor: str | None) -> str:
    texto = normalizar_texto(valor)
    texto = re.sub(r"\b(a|an|the|o|os|as|um|uma|de|do|da|dos|das|of|for|and|e)\b", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def compactar_texto(valor: str | None, limite: int = 900) -> str:
    valor = limpar_markup(valor)
    if not valor:
        return ""
    if len(valor) <= limite:
        return valor
    return valor[: limite - 3].rstrip() + "..."


def extrair_ano(valor: str | None) -> str | None:
    if not valor:
        return None
    resultado = re.search(r"(19|20)\d{2}", valor)
    return resultado.group(0) if resultado else None


def criar_hash_deduplicacao(titulo: str, autores: Iterable[str], data_publicacao: str | None, doi: str | None, isbn: str | None) -> str:
    if doi:
        base = f"doi:{normalizar_texto(doi)}"
    elif isbn:
        base = f"isbn:{normalizar_texto(isbn)}"
    else:
        ano = extrair_ano(data_publicacao) or "unknown"
        base = f"titulo:{normalizar_titulo_dedup(titulo)}|autores:{normalizar_texto(' '.join(autores))}|ano:{ano}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def limitar_pontuacao(valor, padrao: int = 50) -> int:
    try:
        pontuacao = int(valor)
    except Exception:
        return padrao
    return max(0, min(100, pontuacao))


def detectar_alfabeto(valor: str | None) -> str:
    if not valor:
        return "indefinido"
    cirilico = len(re.findall(r"[\u0400-\u04FF]", valor))
    latino = len(re.findall(r"[A-Za-zÀ-ÿ]", valor))
    total = cirilico + latino
    if total == 0:
        return "outro"
    if cirilico / total >= 0.25:
        return "cirilico"
    return "latino"


def data_dias_atras_iso(dias: int) -> str:
    return (date.today() - timedelta(days=dias)).isoformat()


def data_hoje_iso() -> str:
    return date.today().isoformat()


def carimbo_agora() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")
