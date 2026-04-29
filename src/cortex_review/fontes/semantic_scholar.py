from __future__ import annotations

from typing import Iterable
import time

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import get_json_com_retry
from cortex_review.util.seguranca import sanitizar_estrutura


class ClienteSemanticScholar:
    nome = "Semantic Scholar"
    _ultima_requisicao: float = 0.0

    def __init__(self, chave_api: str | None, timeout: int, max_resultados: int) -> None:
        self.chave_api = chave_api
        self.timeout = timeout
        self.max_resultados = min(max_resultados, 20)

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "artigos":
            return []

        cabecalhos = {"User-Agent": "cortex-review/1.0"}
        if self.chave_api:
            cabecalhos["x-api-key"] = self.chave_api

        parametros = {
            "query": consulta,
            "limit": self.max_resultados,
            "fields": "title,authors,year,publicationDate,abstract,url,externalIds,venue",
        }

        intervalo = 1.5 if self.chave_api else 4.0
        agora = time.monotonic()
        decorrido = agora - ClienteSemanticScholar._ultima_requisicao
        if decorrido < intervalo:
            time.sleep(intervalo - decorrido)

        dados = get_json_com_retry(
            fonte=self.nome,
            url="https://api.semanticscholar.org/graph/v1/paper/search",
            params=parametros,
            headers=cabecalhos,
            timeout=self.timeout,
            max_tentativas=4,
            backoff_inicial=10,
            backoff_maximo=120,
            intervalo_minimo=intervalo,
        )
        ClienteSemanticScholar._ultima_requisicao = time.monotonic()

        ano_inicio = int(data_inicio[:4])
        ano_fim = int(data_fim[:4])
        saida = []

        for registro in dados.get("data", []) or []:
            titulo = registro.get("title")
            if not titulo:
                continue

            ano = registro.get("year")
            if ano and not (ano_inicio <= int(ano) <= ano_fim):
                continue

            autores = [autor.get("name") for autor in registro.get("authors", []) if autor.get("name")]
            externos = registro.get("externalIds") or {}

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=autores,
                    data_publicacao=registro.get("publicationDate") or (str(ano) if ano else None),
                    idioma=idioma,
                    categoria="artigos",
                    fonte=self.nome,
                    url=registro.get("url"),
                    doi=externos.get("DOI"),
                    resumo_original=registro.get("abstract"),
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto=sanitizar_estrutura(registro),
                )
            )

        return saida
