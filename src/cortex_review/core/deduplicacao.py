from __future__ import annotations

from .modelos import ItemConhecimento
from cortex_review.util.texto import criar_hash_deduplicacao, normalizar_titulo_dedup, detectar_alfabeto


PREFERENCIA_FONTE = {
    "OpenAlex": 100,
    "Crossref": 90,
    "Google Books": 80,
    "Open Library": 70,
    "arXiv": 60,
    "Semantic Scholar": 50,
    "DOAJ": 40,
}


def preencher_hash(item: ItemConhecimento) -> ItemConhecimento:
    item.hash_deduplicacao = criar_hash_deduplicacao(item.titulo, item.autores, item.data_publicacao, item.doi, item.isbn)
    item.titulo_normalizado_dedup = normalizar_titulo_dedup(item.titulo)
    item.alfabeto_titulo = detectar_alfabeto(item.titulo)
    if item.alfabeto_titulo == "cirilico" and item.idioma in {"en", "pt"}:
        item.alerta_idioma = "Título em alfabeto cirílico apesar da busca em inglês/português. Validar idioma real."
    return item


def chave_dedup_ampla(item: ItemConhecimento) -> str:
    preencher_hash(item)
    if item.doi:
        return f"doi:{item.doi.strip().lower()}"
    if item.isbn:
        return f"isbn:{item.isbn.strip().lower()}"
    if item.url:
        return f"url:{item.url.strip().lower().split('?')[0]}"
    return f"titulo:{item.titulo_normalizado_dedup}"


def deduplicar_pares_finalistas(pares: list[tuple[ItemConhecimento, object]]) -> list[tuple[ItemConhecimento, object]]:
    candidatos = sorted(pares, key=lambda par: _score_preferencia(par[0]), reverse=True)
    usados_hash: set[str] = set()
    usados_titulo: set[str] = set()
    saida: list[tuple[ItemConhecimento, object]] = []
    for item, contexto in candidatos:
        preencher_hash(item)
        chaves = {item.hash_deduplicacao or "", chave_dedup_ampla(item)}
        titulo_key = item.titulo_normalizado_dedup or ""
        if any(c in usados_hash for c in chaves if c) or (titulo_key and titulo_key in usados_titulo):
            continue
        usados_hash.update(c for c in chaves if c)
        if titulo_key:
            usados_titulo.add(titulo_key)
        saida.append((item, contexto))
    return saida


def _score_preferencia(item: ItemConhecimento) -> int:
    score = item.pontuacao_local
    score += PREFERENCIA_FONTE.get(item.fonte, 0)
    if item.doi:
        score += 20
    if item.isbn:
        score += 10
    if item.url:
        score += 5
    if item.resumo_original:
        score += 5
    return score
