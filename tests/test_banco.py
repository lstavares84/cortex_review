import sqlite3
from pathlib import Path

from cortex_review.core.banco import (
    conectar, inserir_ou_atualizar_item, item_ja_analisado, aplicar_cache_em_item,
    marcar_como_lido, marcar_como_ignorado, buscar_itens_nao_exibidos,
)
from cortex_review.core.modelos import ItemConhecimento


def _item_basico(titulo="Demo", descartar=False, status="sonnet_decisao_ok", pontuacao=90):
    item = ItemConhecimento(
        titulo=titulo,
        autores=["Autor"],
        data_publicacao="2025-01-01",
        idioma="en",
        categoria="livros",
        fonte="teste",
        doi=None,
        isbn="9999",
    )
    item.pontuacao_local = pontuacao
    item.pontuacao_relevancia = pontuacao
    item.descartar = descartar
    item.status_curadoria_llm = status
    item.versao_prompt = "v-test"
    return item


def test_insere_e_atualiza_item(tmp_path: Path):
    conexao = conectar(tmp_path / "banco.db")
    item = _item_basico("X")
    foi_inserido, _ = inserir_ou_atualizar_item(conexao, item)
    assert foi_inserido is True
    foi_inserido2, _ = inserir_ou_atualizar_item(conexao, item)
    assert foi_inserido2 is False  # update path


def test_cache_respeita_veredito_positivo(tmp_path: Path):
    conexao = conectar(tmp_path / "banco.db")
    item = _item_basico("Veredito positivo", descartar=False, status="sonnet_decisao_ok")
    inserir_ou_atualizar_item(conexao, item)
    encontrado = item_ja_analisado(conexao, item.hash_deduplicacao, "v-test", cache_descartados_dias=120)
    assert encontrado is not None


def test_cache_respeita_veredito_negativo_recente(tmp_path: Path):
    conexao = conectar(tmp_path / "banco.db")
    item = _item_basico("Veredito negativo", descartar=True, status="descartado_haiku")
    inserir_ou_atualizar_item(conexao, item)
    encontrado = item_ja_analisado(conexao, item.hash_deduplicacao, "v-test", cache_descartados_dias=120)
    assert encontrado is not None, "veredito negativo recente deve estar em cache"


def test_cache_descarta_veredito_negativo_antigo(tmp_path: Path):
    conexao = conectar(tmp_path / "banco.db")
    item = _item_basico("Negativo antigo", descartar=True, status="descartado_haiku")
    inserir_ou_atualizar_item(conexao, item)
    conexao.execute(
        "UPDATE itens SET analisado_por_llm_em='2020-01-01T00:00:00' WHERE hash_deduplicacao=?",
        (item.hash_deduplicacao,),
    )
    conexao.commit()
    encontrado = item_ja_analisado(conexao, item.hash_deduplicacao, "v-test", cache_descartados_dias=30)
    assert encontrado is None


def test_buscar_itens_nao_exibidos_filtra_ignorados(tmp_path: Path):
    conexao = conectar(tmp_path / "banco.db")
    item = _item_basico("Visivel", descartar=False, status="sonnet_decisao_ok")
    _, id_visivel = inserir_ou_atualizar_item(conexao, item)
    item_ig = _item_basico("Ignorado", descartar=False, status="sonnet_decisao_ok")
    item_ig.isbn = "8888"
    _, id_ig = inserir_ou_atualizar_item(conexao, item_ig)
    marcar_como_ignorado(conexao, id_ig)

    linhas = buscar_itens_nao_exibidos(conexao, pontuacao_minima=70)
    ids = {linha["id"] for linha in linhas}
    assert id_visivel in ids
    assert id_ig not in ids


def test_aplicar_cache_preserva_status_original(tmp_path: Path):
    conexao = conectar(tmp_path / "banco.db")
    item = _item_basico("Cache preserva", descartar=True, status="descartado_kindle")
    inserir_ou_atualizar_item(conexao, item)
    linha = item_ja_analisado(conexao, item.hash_deduplicacao, "v-test", cache_descartados_dias=120)
    assert linha is not None
    item_novo = _item_basico("Cache preserva", descartar=False, status="nao_analisado")
    item_novo = aplicar_cache_em_item(item_novo, linha)
    assert item_novo.status_curadoria_llm.startswith("cache:")
    assert "descartado_kindle" in item_novo.status_curadoria_llm
