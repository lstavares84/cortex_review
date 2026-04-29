from cortex_review.util.seguranca import mascarar_segredos, sanitizar_url, sanitizar_estrutura


def test_mascara_google_books_key_em_url():
    texto = "https://www.googleapis.com/books/v1/volumes?q=test&key=AIzaSyABCDEFGHIJKLMNOPQRSTUVWXYZ123456"
    assert "AIza" not in mascarar_segredos(texto) or "AIza***" in mascarar_segredos(texto)


def test_mascara_bearer_token():
    texto = "Authorization: Bearer abc123def456ghi789"
    saida = mascarar_segredos(texto)
    assert "abc123def456ghi789" not in saida
    assert "***" in saida


def test_mascara_app_password_gmail():
    texto = "SENHA_APP_EMAIL=abcd efgh ijkl mnop"
    assert "abcd efgh" not in mascarar_segredos(texto)


def test_mascara_chave_api_anthropic():
    texto = "sk-ant-api03-abcdefghijklmnopqrstuvwxyz0123456789"
    assert "abcdefgh" not in mascarar_segredos(texto)


def test_sanitiza_url_remove_query_sensivel():
    url = "https://api.openalex.org/works?search=foo&mailto=user@example.com&key=secreta"
    saida = sanitizar_url(url)
    assert "mailto=" not in saida
    assert "key=" not in saida
    assert "search=foo" in saida


def test_sanitiza_estrutura_recursivo():
    bruto = {
        "url_canonical": "https://x.com/?key=ABC123XYZ&q=ok",
        "lista": ["Authorization: Bearer xyz", "tudo limpo"],
        "obj": {"nested": "AIzaSy0123456789ABCDEFGHIJKLMNO_qrs"},
    }
    saida = sanitizar_estrutura(bruto)
    assert "ABC123XYZ" not in saida["url_canonical"]
    assert "xyz" not in saida["lista"][0] or "***" in saida["lista"][0]
    assert "AIza***" in saida["obj"]["nested"]


def test_idempotencia_mascaramento():
    texto = "Bearer abc.def.ghi"
    uma_vez = mascarar_segredos(texto)
    duas_vezes = mascarar_segredos(uma_vez)
    assert uma_vez == duas_vezes
