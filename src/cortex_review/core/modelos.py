from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ItemConhecimento:
    titulo: str
    autores: list[str]
    data_publicacao: str | None
    idioma: str
    categoria: str
    fonte: str
    url: str | None = None
    doi: str | None = None
    isbn: str | None = None
    resumo_original: str | None = None
    id_tema: str | None = None
    rotulo_tema_pt: str | None = None
    prioridade: str | None = None
    bruto: dict[str, Any] = field(default_factory=dict)

    hash_deduplicacao: str | None = None
    titulo_normalizado_dedup: str | None = None
    alfabeto_titulo: str = "indefinido"
    alerta_idioma: str | None = None

    pontuacao_local: int = 0
    motivo_local: str | None = None
    descartado_localmente: bool = False

    pontuacao_triagem: int | None = None
    passou_triagem: bool | None = None
    motivo_triagem: str | None = None

    resumo_pt: str | None = None
    pontuacao_relevancia: int | None = None
    motivo_relevancia: str | None = None
    aplicacao_pratica: str | None = None
    conexao_com_usuario: str | None = None
    nivel_prioridade: str | None = None
    tipos_de_valor: list[str] = field(default_factory=list)
    densidade_tecnica: str | None = None
    risco_generico: str | None = None
    hard_scifi: bool = False
    existe_na_biblioteca: bool = False
    nivel_redundancia: str | None = None
    titulo_kindle_referencia: str | None = None
    motivo_biblioteca: str | None = None
    lacuna_preenchida: str | None = None
    motivo_para_ler_agora: str | None = None
    perguntas_respondidas: list[str] = field(default_factory=list)
    descartar: bool = False
    justificativa_descarte: str | None = None

    status_curadoria_llm: str = "nao_analisado"
    modelo_llm_usado: str | None = None
    versao_prompt: str | None = None
    erro_llm: str | None = None
    tentativas_llm: int = 0
    tokens_estimados_entrada: int | None = None

    @property
    def autores_texto(self) -> str:
        return ", ".join(self.autores) if self.autores else "Autor não identificado"
