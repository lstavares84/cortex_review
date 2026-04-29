from cortex_review.core.modelos import ItemConhecimento
from cortex_review.llm.curadoria import (
    aplicar_resultado_decisao,
    aplicar_resultado_triagem,
    aplicar_resumo_completo,
    curadoria_sem_llm,
    montar_carga_item,
    montar_carga_lote,
)


def _item(titulo="X"):
    item = ItemConhecimento(
        titulo=titulo,
        autores=["Autor"],
        data_publicacao="2025-01-01",
        idioma="en",
        categoria="artigos",
        fonte="teste",
    )
    item.pontuacao_local = 80
    return item


def test_curadoria_sem_llm_preenche_campos_padrao():
    item = curadoria_sem_llm(_item(), versao_prompt="v1")
    assert item.status_curadoria_llm == "fallback_local"
    assert item.versao_prompt == "v1"
    assert item.nivel_prioridade in {"Alta", "Média", "Baixa"}


def test_aplicar_resultado_triagem_marca_descartado():
    item = _item()
    resposta = {"passar_para_curadoria_final": False, "nota_triagem_0_100": 30, "motivo": "fora", "descartar": True}
    item = aplicar_resultado_triagem(item, resposta)
    assert item.descartar is True
    assert item.justificativa_descarte == "fora"


def test_aplicar_resultado_decisao_marca_kindle_existente_como_descartado():
    item = _item()
    resposta = {
        "resumo_pt": "x", "relevancia_0_100": 90, "motivo_relevancia": "ok",
        "ja_existe_na_biblioteca": True, "descartar": False,
    }
    item = aplicar_resultado_decisao(item, resposta, modelo="claude-x", versao_prompt="v1")
    assert item.descartar is True
    assert "biblioteca" in (item.justificativa_descarte or "").lower()


def test_aplicar_resumo_completo_atualiza_status():
    item = _item()
    item.status_curadoria_llm = "sonnet_decisao_ok"
    aplicar_resumo_completo(item, {"resumo_pt": "novo resumo", "perguntas_que_o_item_ajuda_a_responder": ["q1", "q2"]})
    assert item.status_curadoria_llm == "sonnet_resumo_ok"
    assert item.perguntas_respondidas == ["q1", "q2"]


def test_montar_carga_item_e_lote_geram_dict_serializavel():
    import json
    item = _item()
    item.hash_deduplicacao = "abc"
    carga_item = montar_carga_item(item, contexto_biblioteca={"ja_existe": False}, modo_resumo="decisao")
    json.dumps(carga_item, ensure_ascii=False)
    carga_lote = montar_carga_lote([(item, object())])
    json.dumps(carga_lote, ensure_ascii=False)
    assert carga_lote["itens"][0]["id"] == "abc"
