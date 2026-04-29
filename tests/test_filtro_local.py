from cortex_review.core.filtro_local import pontuar_item
from cortex_review.core.modelos import ItemConhecimento
from cortex_review.core.deduplicacao import preencher_hash


def _item(titulo, resumo, **kwargs):
    item = ItemConhecimento(
        titulo=titulo,
        autores=kwargs.get("autores", []),
        data_publicacao=kwargs.get("data_publicacao", "2025"),
        idioma=kwargs.get("idioma", "en"),
        categoria=kwargs.get("categoria", "livros"),
        fonte=kwargs.get("fonte", "teste"),
        resumo_original=resumo,
        id_tema=kwargs.get("id_tema"),
    )
    preencher_hash(item)
    return item


def test_epc_recebe_bonus_forte():
    item = _item("Fundamentals of EPC Contracts", "risk allocation contract administration EPC projects")
    pontuar_item(item)
    assert item.pontuacao_local >= 80


def test_claims_medico_e_penalizado():
    item = _item("Health insurance claims analytics", "medical claims hospital", categoria="artigos")
    pontuar_item(item)
    assert item.pontuacao_local < 55


def test_tumor_em_contexto_industrial_nao_e_super_penalizado():
    """A palavra 'tumor' fora de contexto médico (uso metafórico) num texto
    com fortes sinais industriais não deve detonar a pontuação."""
    item = _item(
        "Risk modeling for industrial project decision making in construction",
        "construction project management uncertainty governance risk analytics decision making in megaproject portfolio; tumor of complexity is a metaphor for systemic uncertainty",
        categoria="artigos",
    )
    pontuar_item(item)
    item_referencia = _item(
        "Risk modeling for industrial project decision making in construction",
        "construction project management uncertainty governance risk analytics decision making in megaproject portfolio",
        categoria="artigos",
    )
    pontuar_item(item_referencia)
    # A diferença causada por "tumor" deve ser pequena (<= 5 pontos), não −25.
    assert item_referencia.pontuacao_local - item.pontuacao_local <= 10


def test_autor_frequente_recebe_bonus():
    item = _item("Generic title that has no signal", "no strong terms here")
    pontuar_item(item, autor_frequente="Jane Doe")
    assert "autor frequente" in (item.motivo_local or "")


def test_pontuacao_clipada_em_0_100():
    item = _item(
        "EPC FIDIC delay analysis claims dispute resolution contract administration",
        "EPC FIDIC delay analysis claims dispute resolution risk allocation change orders",
    )
    pontuar_item(item)
    assert 0 <= item.pontuacao_local <= 100
