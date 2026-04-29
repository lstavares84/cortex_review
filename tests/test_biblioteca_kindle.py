from pathlib import Path

from cortex_review.core.biblioteca_kindle import BibliotecaKindle


def test_biblioteca_inexistente_nao_quebra(tmp_path: Path):
    bib = BibliotecaKindle(tmp_path / "inexistente.txt")
    res = bib.comparar("Qualquer Título", ["Autor"])
    assert res.existe is False
    assert bib.autores_frequentes == set()


def test_detecta_titulo_identico(tmp_path: Path):
    arquivo = tmp_path / "kindle.txt"
    arquivo.write_text("Fundamentals of EPC Contracts\nDelay Analysis in Construction\n", encoding="utf-8")
    bib = BibliotecaKindle(arquivo)
    res = bib.comparar("Fundamentals of EPC Contracts", [])
    assert res.existe is True
    assert res.nivel_redundancia == "alto"


def test_jaccard_evita_falso_positivo(tmp_path: Path):
    arquivo = tmp_path / "kindle.txt"
    arquivo.write_text("Project Management for Construction\n", encoding="utf-8")
    bib = BibliotecaKindle(arquivo)
    # Esse título tem subtítulo extenso — Jaccard simétrico deve ficar abaixo de 0.85.
    res = bib.comparar("Project Management for Construction Engineering and Industrial Megaprojects", [])
    assert res.existe is False


def test_extrai_autores_frequentes(tmp_path: Path):
    arquivo = tmp_path / "kindle.txt"
    arquivo.write_text(
        "Livro 1\nPor Jane Doe\nLivro 2\nPor Jane Doe\nLivro 3\nBy Some Author\n",
        encoding="utf-8",
    )
    bib = BibliotecaKindle(arquivo)
    assert any("jane doe" in nome for nome in bib.autores_frequentes)
    assert bib.autor_e_frequente(["Jane Doe"]) == "Jane Doe"
    assert bib.autor_e_frequente(["Some Author"]) is None  # só 1 ocorrência
