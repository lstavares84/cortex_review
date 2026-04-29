from __future__ import annotations

from typing import Iterable
import requests

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import get_json_com_retry
from cortex_review.util.seguranca import sanitizar_estrutura


class ClienteDoaj:
    nome = "DOAJ"

    def __init__(self, timeout: int, max_resultados: int) -> None:
        self.timeout = timeout
        self.max_resultados = max_resultados

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "artigos":
            return []

        url = f"https://doaj.org/api/search/articles/{requests.utils.quote(consulta)}"
        parametros = {"page": 1, "pageSize": min(self.max_resultados, 100), "sort": "created_date:desc"}

        dados = get_json_com_retry(
            fonte=self.nome,
            url=url,
            params=parametros,
            timeout=self.timeout,
            max_tentativas=3,
            backoff_inicial=5,
            backoff_maximo=60,
            intervalo_minimo=1.0,
        )

        saida = []
        for registro in dados.get("results", []) or []:
            bib = registro.get("bibjson") or {}
            titulo = bib.get("title")
            if not titulo:
                continue

            ano = bib.get("year")
            if ano and not (int(data_inicio[:4]) <= int(ano) <= int(data_fim[:4])):
                continue

            autores = [autor.get("name") for autor in bib.get("author", []) if autor.get("name")]
            doi = None
            for identificador in bib.get("identifier", []) or []:
                if identificador.get("type") == "doi":
                    doi = identificador.get("id")
                    break

            links = bib.get("link", []) or []

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=autores,
                    data_publicacao=str(ano) if ano else None,
                    idioma=idioma,
                    categoria="artigos",
                    fonte=self.nome,
                    url=links[0].get("url") if links else None,
                    doi=doi,
                    resumo_original=bib.get("abstract"),
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto=sanitizar_estrutura(registro),
                )
            )

        return saida
