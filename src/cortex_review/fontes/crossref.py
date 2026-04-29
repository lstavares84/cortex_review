from __future__ import annotations

import logging
from typing import Iterable

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.fontes.resiliencia import ErroFonteTemporario, get_json_com_retry
from cortex_review.util.seguranca import sanitizar_estrutura


class ClienteCrossref:
    nome = "Crossref"

    def __init__(self, timeout: int, max_resultados: int, email: str | None = None) -> None:
        self.timeout = timeout
        self.max_resultados = max_resultados
        self.email = email
        # Desativado automaticamente na primeira vez que language: causa 400.
        self._filtro_idioma_ativo = True

    def buscar(self, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str, tema: dict) -> Iterable[ItemConhecimento]:
        if categoria != "artigos":
            return []
        if not self._filtro_idioma_ativo:
            return self._buscar(consulta, idioma, categoria, data_inicio, data_fim, tema, filtrar_idioma=False)
        try:
            return self._buscar(consulta, idioma, categoria, data_inicio, data_fim, tema, filtrar_idioma=True)
        except ErroFonteTemporario as erro:
            if erro.tipo == "client" and idioma in {"en", "pt"}:
                # Crossref rejeitou o filtro language: — desativa para toda a execução.
                self._filtro_idioma_ativo = False
                logging.warning(
                    "[CROSSREF] Filtro language:%s causou 400 — desativado para esta execução. consulta=%s",
                    idioma, consulta,
                )
                return self._buscar(consulta, idioma, categoria, data_inicio, data_fim, tema, filtrar_idioma=False)
            raise

    def _buscar(
        self,
        consulta: str,
        idioma: str,
        categoria: str,
        data_inicio: str,
        data_fim: str,
        tema: dict,
        filtrar_idioma: bool,
    ) -> list[ItemConhecimento]:
        filtros = [
            f"from-pub-date:{data_inicio}",
            f"until-pub-date:{data_fim}",
            "type:journal-article",
        ]
        if filtrar_idioma and idioma in {"en", "pt"}:
            filtros.append(f"language:{idioma}")

        parametros = {
            "query": consulta,
            "filter": ",".join(filtros),
            "rows": min(self.max_resultados, 100),
            "sort": "published",
            "order": "desc",
        }
        if self.email:
            parametros["mailto"] = self.email

        dados = get_json_com_retry(
            fonte=self.nome,
            url="https://api.crossref.org/works",
            params=parametros,
            headers={"User-Agent": "cortex-review/1.1"},
            timeout=self.timeout,
            max_tentativas=3,
            backoff_inicial=5,
            backoff_maximo=60,
            intervalo_minimo=0.5,
        )

        saida = []
        for registro in dados.get("message", {}).get("items", []) or []:
            titulos = registro.get("title") or []
            titulo = titulos[0] if titulos else None
            if not titulo:
                continue

            autores = []
            for autor in registro.get("author", []) or []:
                nome = " ".join(parte for parte in [autor.get("given"), autor.get("family")] if parte)
                if nome:
                    autores.append(nome)

            saida.append(
                ItemConhecimento(
                    titulo=titulo,
                    autores=autores,
                    data_publicacao=_extrair_data(registro),
                    idioma=idioma,
                    categoria="artigos",
                    fonte=self.nome,
                    url=registro.get("URL"),
                    doi=registro.get("DOI"),
                    resumo_original=_limpar_resumo(registro.get("abstract")),
                    id_tema=tema["id"],
                    rotulo_tema_pt=tema["rotulo_pt"],
                    prioridade=tema.get("prioridade"),
                    bruto=sanitizar_estrutura(registro),
                )
            )

        return saida


def _extrair_data(registro: dict) -> str | None:
    for campo in ["published-online", "published-print", "published", "issued"]:
        valor = registro.get(campo) or {}
        partes = valor.get("date-parts") or []
        if partes and partes[0]:
            ymd = partes[0]
            if len(ymd) == 1:
                return f"{ymd[0]:04d}"
            if len(ymd) == 2:
                return f"{ymd[0]:04d}-{ymd[1]:02d}"
            return f"{ymd[0]:04d}-{ymd[1]:02d}-{ymd[2]:02d}"
    return None


def _limpar_resumo(valor: str | None) -> str | None:
    if not valor:
        return None
    return valor.replace("<jats:p>", "").replace("</jats:p>", "").replace("<p>", "").replace("</p>", "").strip()
