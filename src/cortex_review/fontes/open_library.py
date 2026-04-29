from __future__ import annotations

from typing import Iterable

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import get_json_com_retry
from cortex_review.util.seguranca import sanitizar_estrutura


class ClienteOpenLibrary:
    """Cliente do Open Library.

    Usa ``publish_year`` (todos os anos de publicação/edições) em vez de
    ``first_publish_year`` para captar lançamentos novos e novas edições.
    """

    nome = "Open Library"

    def __init__(self, timeout: int, max_resultados: int) -> None:
        self.timeout = timeout
        self.max_resultados = max_resultados

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "livros":
            return []

        codigo_idioma = "eng" if idioma == "en" else "por"
        ano_inicio = int(data_inicio[:4])
        ano_fim = int(data_fim[:4])

        parametros = {
            "q": consulta,
            "language": codigo_idioma,
            "limit": self.max_resultados,
            "sort": "new",
            "fields": "key,title,author_name,first_publish_year,publish_year,publish_date,isbn",
        }

        dados = get_json_com_retry(
            fonte=self.nome,
            url="https://openlibrary.org/search.json",
            params=parametros,
            timeout=self.timeout,
            max_tentativas=3,
            backoff_inicial=5,
            backoff_maximo=60,
            intervalo_minimo=0.5,
        )

        saida = []
        for registro in dados.get("docs", []) or []:
            titulo = registro.get("title")
            if not titulo:
                continue

            anos = _coletar_anos(registro)
            ano_recente = max(anos) if anos else None

            if ano_recente is None:
                continue
            if not (ano_inicio <= ano_recente <= ano_fim):
                continue

            chave = registro.get("key")
            lista_isbn = registro.get("isbn") or []

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=registro.get("author_name", []) or [],
                    data_publicacao=str(ano_recente),
                    idioma=idioma,
                    categoria="livros",
                    fonte=self.nome,
                    url=f"https://openlibrary.org{chave}" if chave else None,
                    isbn=lista_isbn[0] if lista_isbn else None,
                    resumo_original=None,
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto=sanitizar_estrutura(registro),
                )
            )

        return saida


def _coletar_anos(registro: dict) -> list[int]:
    anos: list[int] = []
    for valor in registro.get("publish_year", []) or []:
        try:
            anos.append(int(valor))
        except (TypeError, ValueError):
            continue
    for valor in registro.get("publish_date", []) or []:
        ano = _ano_de_string(valor)
        if ano is not None:
            anos.append(ano)
    primeiro = registro.get("first_publish_year")
    if primeiro is not None:
        try:
            anos.append(int(primeiro))
        except (TypeError, ValueError):
            pass
    return anos


def _ano_de_string(valor: str | None) -> int | None:
    if not valor or not isinstance(valor, str):
        return None
    for parte in valor.split():
        parte = parte.strip(",.;:")
        if parte.isdigit() and len(parte) == 4:
            return int(parte)
    return None
