import json
from cortex_review.llm.cliente_claude import _extrair_json


def test_extrai_json_simples():
    texto = '{"a": 1, "b": "x"}'
    assert _extrair_json(texto) == {"a": 1, "b": "x"}


def test_extrai_json_em_code_fence():
    texto = '```json\n{"a": 1}\n```'
    assert _extrair_json(texto) == {"a": 1}


def test_extrai_json_em_code_fence_sem_lang():
    texto = '```\n{"a": 1}\n```'
    assert _extrair_json(texto) == {"a": 1}


def test_extrai_json_com_texto_antes_e_depois():
    texto = 'Aqui está: {"a": [1, 2, {"b": 3}]} (fim)'
    assert _extrair_json(texto) == {"a": [1, 2, {"b": 3}]}


def test_extrai_json_com_aninhamento_profundo():
    obj = {"x": {"y": {"z": [1, {"k": "v"}]}}}
    texto = "  " + json.dumps(obj) + "  "
    assert _extrair_json(texto) == obj


def test_extrai_json_levanta_em_texto_invalido():
    import pytest
    with pytest.raises(Exception):
        _extrair_json("isto não tem json")


def test_extrai_json_levanta_em_string_vazia():
    import pytest
    with pytest.raises(Exception):
        _extrair_json("")
