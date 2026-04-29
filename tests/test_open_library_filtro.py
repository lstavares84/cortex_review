from cortex_review.fontes.open_library import _coletar_anos, _ano_de_string


def test_ano_de_string_extrai_4_digitos():
    assert _ano_de_string("Jan 12, 2024") == 2024
    assert _ano_de_string("2025") == 2025
    assert _ano_de_string("2025-03-15") is None  # split por espaço, com hífen não bate
    assert _ano_de_string(None) is None
    assert _ano_de_string("") is None


def test_coletar_anos_combina_publish_year_e_publish_date():
    registro = {
        "publish_year": [2010, 2018, 2024],
        "publish_date": ["Jan 2025", "2014"],
        "first_publish_year": 2009,
    }
    anos = _coletar_anos(registro)
    assert max(anos) == 2025
    assert 2009 in anos


def test_coletar_anos_lida_com_dados_invalidos():
    registro = {
        "publish_year": ["bad", None, 2020],
        "publish_date": [None],
        "first_publish_year": "nope",
    }
    anos = _coletar_anos(registro)
    assert anos == [2020]


def test_coletar_anos_retorna_vazio_quando_sem_dados():
    assert _coletar_anos({}) == []
    assert _coletar_anos({"publish_year": []}) == []
