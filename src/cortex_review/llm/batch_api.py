"""Wrapper opcional para a Batch API da Anthropic.

Em v1.0 não está integrado ao pipeline (que usa o caminho síncrono com
prompt caching). Mantido como utilitário para experimentos futuros e para
permitir que ``USAR_BATCH_API=true`` deixe um lote pronto para uso manual.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import requests


class ClienteBatchClaude:
    def __init__(self, chave_api: str, pasta_lotes: Path, timeout: int = 90) -> None:
        self.chave_api = chave_api
        self.pasta_lotes = pasta_lotes
        self.timeout = timeout
        self.pasta_lotes.mkdir(parents=True, exist_ok=True)

    def criar_lote(self, nome: str, requisicoes: list[dict[str, Any]]) -> dict[str, Any]:
        corpo = {"requests": requisicoes}
        resposta = requests.post(
            "https://api.anthropic.com/v1/messages/batches",
            headers=self._headers(),
            json=corpo,
            timeout=self.timeout,
        )
        resposta.raise_for_status()
        dados = resposta.json()
        (self.pasta_lotes / f"{nome}_batch.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        logging.info("[BATCH] Lote %s criado: id=%s", nome, dados.get("id"))
        return dados

    def consultar_lote(self, id_lote: str) -> dict[str, Any]:
        resposta = requests.get(
            f"https://api.anthropic.com/v1/messages/batches/{id_lote}",
            headers=self._headers(),
            timeout=self.timeout,
        )
        resposta.raise_for_status()
        return resposta.json()

    def baixar_resultados(self, results_url: str, nome: str) -> Path:
        resposta = requests.get(results_url, headers=self._headers(), timeout=self.timeout)
        resposta.raise_for_status()
        caminho = self.pasta_lotes / f"{nome}_resultados.jsonl"
        caminho.write_bytes(resposta.content)
        return caminho

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self.chave_api,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }


def montar_requisicao_lote(custom_id: str, modelo: str, prompt_sistema: str, carga_usuario: dict[str, Any], max_tokens: int = 1000) -> dict[str, Any]:
    """Helper para construir o formato de uma requisição dentro de um lote."""
    return {
        "custom_id": custom_id,
        "params": {
            "model": modelo,
            "max_tokens": max_tokens,
            "system": prompt_sistema,
            "messages": [
                {"role": "user", "content": json.dumps(carga_usuario, ensure_ascii=False)}
            ],
        },
    }
