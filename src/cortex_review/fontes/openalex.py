from __future__ import annotations

from typing import Iterable

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import get_json_com_retry
from cortex_review.util.seguranca import sanitizar_estrutura


class ClienteOpenAlex:
    nome = "OpenAlex"

    def __init__(self, email: str | None, chave_api: str | None, timeout: int, max_resultados: int) -> None:
        self.email = email
        self.chave_api = chave_api
        self.timeout = timeout
        self.max_resultados = max_resultados

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "artigos":
            return []

        filtros = [
            f"from_publication_date:{data_inicio}",
            f"to_publication_date:{data_fim}",
            f"language:{idioma}",
        ]

        parametros = {
            "search": consulta,
            "filter": ",".join(filtros),
            "per-page": min(self.max_resultados, 200),
            "sort": "publication_date:desc",
        }
        if self.email:
            parametros["mailto"] = self.email

        cabecalhos = {"User-Agent": "cortex-review/1.0"}
        if self.chave_api:
            cabecalhos["Authorization"] = f"Bearer {self.chave_api}"

        dados = get_json_com_retry(
            fonte=self.nome,
            url="https://api.openalex.org/works",
            params=parametros,
            headers=cabecalhos,
            timeout=self.timeout,
            max_tentativas=3,
            backoff_inicial=5,
            backoff_maximo=60,
            intervalo_minimo=0.5,
        )

        saida = []
        for registro in dados.get("results", []) or []:
            titulo = registro.get("title") or registro.get("display_name")
            if not titulo:
                continue

            autores = []
            for autoria in registro.get("authorships", []) or []:
                nome = (autoria.get("author") or {}).get("display_name")
                if nome:
                    autores.append(nome)

            doi = registro.get("doi")
            if doi and doi.startswith("https://doi.org/"):
                doi = doi.replace("https://doi.org/", "")

            localizacao = registro.get("primary_location") or {}

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=autores,
                    data_publicacao=registro.get("publication_date"),
                    idioma=idioma,
                    categoria="artigos",
                    fonte=self.nome,
                    url=localizacao.get("landing_page_url") or registro.get("id"),
                    doi=doi,
                    resumo_original=_montar_resumo(registro.get("abstract_inverted_index")),
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto=sanitizar_estrutura(registro),
                )
            )

        return saida


def _montar_resumo(indice):
    if not indice:
        return None
    palavras = []
    for palavra, posicoes in indice.items():
        for posicao in posicoes:
            palavras.append((posicao, palavra))
    palavras.sort()
    return " ".join(palavra for _, palavra in palavras)
