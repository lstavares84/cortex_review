from __future__ import annotations

from typing import Iterable

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import get_json_com_retry
from cortex_review.util.seguranca import sanitizar_estrutura
from cortex_review.util.texto import extrair_ano


class ClienteGoogleBooks:
    nome = "Google Books"

    def __init__(self, chave_api: str | None, timeout: int, max_resultados: int) -> None:
        self.chave_api = chave_api
        self.timeout = timeout
        self.max_resultados = min(max_resultados, 40)

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "livros":
            return []

        parametros = {
            "q": consulta,
            "langRestrict": idioma,
            "orderBy": "newest",
            "maxResults": self.max_resultados,
            "printType": "books",
        }
        if self.chave_api:
            parametros["key"] = self.chave_api

        dados = get_json_com_retry(
            fonte=self.nome,
            url="https://www.googleapis.com/books/v1/volumes",
            params=parametros,
            timeout=self.timeout,
            max_tentativas=4,
            backoff_inicial=10,
            backoff_maximo=120,
            intervalo_minimo=1.5,
        )

        ano_inicio = int(data_inicio[:4])
        ano_fim = int(data_fim[:4])
        saida = []

        for registro in dados.get("items", []) or []:
            info = registro.get("volumeInfo", {}) or {}
            titulo = info.get("title")
            if not titulo:
                continue

            data_publicacao = info.get("publishedDate")
            ano = extrair_ano(data_publicacao)
            if ano and not (ano_inicio <= int(ano) <= ano_fim):
                continue

            isbn = None
            for identificador in info.get("industryIdentifiers", []) or []:
                if identificador.get("type") in {"ISBN_13", "ISBN_10"}:
                    isbn = identificador.get("identifier")
                    break

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=info.get("authors", []) or [],
                    data_publicacao=data_publicacao,
                    idioma=idioma,
                    categoria="livros",
                    fonte=self.nome,
                    url=info.get("infoLink") or info.get("canonicalVolumeLink"),
                    isbn=isbn,
                    resumo_original=info.get("description"),
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto=sanitizar_estrutura(registro),
                )
            )

        return saida
