from __future__ import annotations

from typing import Any

from cortex_review.core.modelos import ItemConhecimento
from cortex_review.util.texto import compactar_texto, limitar_pontuacao


def montar_carga_item(item: ItemConhecimento, contexto_biblioteca: dict | None = None, modo_resumo: str = "decisao") -> dict:
    limite_resumo = 1800 if modo_resumo == "decisao" else 3200
    return {
        "id": item.hash_deduplicacao,
        "titulo": item.titulo,
        "autores": item.autores,
        "data_publicacao": item.data_publicacao,
        "idioma_informado_pela_fonte": item.idioma,
        "alfabeto_titulo": item.alfabeto_titulo,
        "alerta_idioma": item.alerta_idioma,
        "categoria": item.categoria,
        "fonte": item.fonte,
        "doi": item.doi,
        "isbn": item.isbn,
        "url": item.url,
        "tema": item.rotulo_tema_pt,
        "prioridade_do_tema": item.prioridade,
        "pontuacao_local": item.pontuacao_local,
        "motivo_local": item.motivo_local,
        "hard_scifi_detectado_localmente": item.hard_scifi,
        "resumo_original": compactar_texto(item.resumo_original, limite_resumo),
        "biblioteca_do_usuario": contexto_biblioteca or {},
    }


def montar_carga_lote(itens: list[tuple[ItemConhecimento, object]]) -> dict:
    return {
        "itens": [
            {
                "id": item.hash_deduplicacao,
                "titulo": item.titulo,
                "autores": item.autores[:4],
                "data_publicacao": item.data_publicacao,
                "idioma": item.idioma,
                "alfabeto_titulo": item.alfabeto_titulo,
                "categoria": item.categoria,
                "fonte": item.fonte,
                "tema": item.rotulo_tema_pt,
                "pontuacao_local": item.pontuacao_local,
                "motivo_local": item.motivo_local,
                "resumo_original": compactar_texto(item.resumo_original, 1500),
            }
            for item, _ in itens
        ]
    }


def aplicar_resultado_triagem(item: ItemConhecimento, resposta: dict[str, Any]) -> ItemConhecimento:
    item.passou_triagem = bool(resposta.get("passar_para_curadoria_final", False))
    item.pontuacao_triagem = limitar_pontuacao(resposta.get("nota_triagem_0_100"), item.pontuacao_local)
    item.motivo_triagem = resposta.get("motivo") or "Sem motivo informado."
    item.hard_scifi = bool(resposta.get("hard_scifi", item.hard_scifi))
    item.descartar = bool(resposta.get("descartar", False))
    if item.descartar and not item.justificativa_descarte:
        item.justificativa_descarte = item.motivo_triagem
    return item


def aplicar_resultado_decisao(item: ItemConhecimento, resposta: dict[str, Any], modelo: str, versao_prompt: str) -> ItemConhecimento:
    item.resumo_pt = resposta.get("resumo_pt") or resumo_fallback(item)
    item.pontuacao_relevancia = limitar_pontuacao(resposta.get("relevancia_0_100"), item.pontuacao_local)
    item.nivel_prioridade = resposta.get("nivel_prioridade")
    item.motivo_relevancia = resposta.get("motivo_relevancia")
    item.aplicacao_pratica = resposta.get("aplicacao_pratica")
    item.conexao_com_usuario = resposta.get("conexao_com_interesses_do_usuario")
    item.tipos_de_valor = resposta.get("tipo_de_valor") or []
    item.densidade_tecnica = resposta.get("densidade_tecnica")
    item.risco_generico = resposta.get("risco_de_ser_generico")
    item.hard_scifi = bool(resposta.get("hard_scifi", item.hard_scifi))
    item.existe_na_biblioteca = bool(resposta.get("ja_existe_na_biblioteca", item.existe_na_biblioteca))
    item.nivel_redundancia = resposta.get("grau_de_redundancia") or item.nivel_redundancia
    item.titulo_kindle_referencia = resposta.get("titulo_kindle_referencia") or item.titulo_kindle_referencia
    item.motivo_biblioteca = resposta.get("motivo_biblioteca") or item.motivo_biblioteca
    item.lacuna_preenchida = resposta.get("lacuna_que_preenche")
    item.motivo_para_ler_agora = resposta.get("motivo_para_ler_agora")
    item.descartar = bool(resposta.get("descartar", False))
    item.justificativa_descarte = resposta.get("justificativa_descarte")
    item.status_curadoria_llm = "sonnet_decisao_ok"
    item.modelo_llm_usado = modelo
    item.versao_prompt = versao_prompt
    item.tentativas_llm += 1

    if item.existe_na_biblioteca:
        item.descartar = True
        item.justificativa_descarte = item.justificativa_descarte or "Item já existente ou muito próximo da biblioteca Kindle."

    return item


def aplicar_resumo_completo(item: ItemConhecimento, resposta: dict[str, Any]) -> ItemConhecimento:
    if resposta.get("resumo_pt"):
        item.resumo_pt = resposta["resumo_pt"]
    if resposta.get("aplicacao_pratica"):
        item.aplicacao_pratica = resposta["aplicacao_pratica"]
    if resposta.get("motivo_para_ler_agora"):
        item.motivo_para_ler_agora = resposta["motivo_para_ler_agora"]
    perguntas = resposta.get("perguntas_que_o_item_ajuda_a_responder") or []
    item.perguntas_respondidas = perguntas[:5]
    if item.status_curadoria_llm == "sonnet_decisao_ok":
        item.status_curadoria_llm = "sonnet_resumo_ok"
    return item


def curadoria_sem_llm(item: ItemConhecimento, versao_prompt: str = "local") -> ItemConhecimento:
    item.passou_triagem = item.pontuacao_local >= 55
    item.pontuacao_triagem = item.pontuacao_local
    item.motivo_triagem = item.motivo_triagem or "Triagem local sem LLM."
    item.resumo_pt = item.resumo_pt or resumo_fallback(item)
    item.pontuacao_relevancia = item.pontuacao_relevancia or item.pontuacao_local
    item.nivel_prioridade = item.nivel_prioridade or ("Alta" if item.pontuacao_relevancia >= 85 else ("Média" if item.pontuacao_relevancia >= 75 else "Baixa"))
    item.motivo_relevancia = item.motivo_relevancia or item.motivo_local
    item.aplicacao_pratica = item.aplicacao_pratica or "Aplicação será avaliada manualmente."
    item.conexao_com_usuario = item.conexao_com_usuario or f"Conectado ao tema {item.rotulo_tema_pt}."
    item.nivel_redundancia = item.nivel_redundancia or "baixo"
    item.risco_generico = item.risco_generico or "Médio"
    item.densidade_tecnica = item.densidade_tecnica or "Média"
    item.descartar = item.descartar or item.pontuacao_relevancia < 60 or item.existe_na_biblioteca
    item.status_curadoria_llm = "fallback_local"
    item.versao_prompt = versao_prompt
    return item


def resumo_fallback(item: ItemConhecimento) -> str:
    base = compactar_texto(item.resumo_original, 700) or "Resumo original não disponível na fonte consultada."
    return f"Item identificado no tema {item.rotulo_tema_pt}. {base}"
