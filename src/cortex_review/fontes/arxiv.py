from __future__ import annotations

from typing import Iterable
import re
import xml.etree.ElementTree as ET

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import get_text_com_retry


class ClienteArxiv:
    nome = "arXiv"

    def __init__(self, timeout: int, max_resultados: int) -> None:
        self.timeout = timeout
        self.max_resultados = max_resultados

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "artigos" or idioma != "en":
            return []

        parametros = {
            "search_query": f'all:"{consulta}"',
            "start": 0,
            "max_results": min(self.max_resultados, 100),
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }

        texto = get_text_com_retry(
            fonte=self.nome,
            url="https://export.arxiv.org/api/query",
            params=parametros,
            timeout=min(self.timeout, 15),
            max_tentativas=3,
            backoff_inicial=5,
            backoff_maximo=60,
            intervalo_minimo=3.0,
        )

        raiz = ET.fromstring(texto)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        saida = []

        for entrada in raiz.findall("atom:entry", ns):
            titulo = _limpar(entrada.findtext("atom:title", default="", namespaces=ns))
            if not titulo:
                continue

            publicado = entrada.findtext("atom:published", default="", namespaces=ns)[:10]
            if publicado and not (data_inicio <= publicado <= data_fim):
                continue

            autores = []
            for autor in entrada.findall("atom:author", ns):
                nome = autor.findtext("atom:name", default="", namespaces=ns)
                if nome:
                    autores.append(nome)

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=autores,
                    data_publicacao=publicado,
                    idioma="en",
                    categoria="artigos",
                    fonte=self.nome,
                    url=entrada.findtext("atom:id", default="", namespaces=ns),
                    resumo_original=_limpar(entrada.findtext("atom:summary", default="", namespaces=ns)),
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto={"fonte": "arxiv_atom"},
                )
            )

        return saida


def _limpar(valor: str) -> str:
    return re.sub(r"\s+", " ", valor or "").strip()
