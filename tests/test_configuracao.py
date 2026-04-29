import os
from cortex_review.configuracao import _booleano, _limpar_senha, carregar_configuracao


def test_booleano_aceita_variantes_pt():
    assert _booleano("sim") is True
    assert _booleano("true") is True
    assert _booleano("1") is True
    assert _booleano("não") is False
    assert _booleano("0") is False
    assert _booleano(None, padrao=True) is True


def test_limpar_senha_remove_nbsp_espacos():
    assert _limpar_senha("abcd efgh ijkl mnop") == "abcdefghijklmnop"
    assert _limpar_senha("abcd\xa0efgh\xa0ijkl\xa0mnop") == "abcdefghijklmnop"
    assert _limpar_senha("\t abcd  ") == "abcd"
    assert _limpar_senha("") is None
    assert _limpar_senha(None) is None


def test_limpar_senha_remove_zero_width():
    senha_com_invisiveis = "ab​cd‌ef‍gh"
    assert _limpar_senha(senha_com_invisiveis) == "abcdefgh"


def test_carregar_configuracao_define_paths_absolutos(monkeypatch, tmp_path):
    monkeypatch.delenv("CHAVE_API_ANTHROPIC", raising=False)
    monkeypatch.delenv("USUARIO_EMAIL", raising=False)
    config = carregar_configuracao()
    assert config.caminho_banco.is_absolute()
    assert config.pasta_relatorios.is_absolute()
    assert config.versao_prompt
    assert isinstance(config.tamanho_lote_triagem, int)
