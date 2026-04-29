from __future__ import annotations

from pathlib import Path
from cortex_review.util.texto import carimbo_agora


ORDEM_SECOES = [
    ("en", "livros", "INGLÊS", "LIVROS"),
    ("en", "artigos", "INGLÊS", "ARTIGOS CIENTÍFICOS"),
    ("pt", "livros", "PORTUGUÊS", "LIVROS"),
    ("pt", "artigos", "PORTUGUÊS", "ARTIGOS CIENTÍFICOS"),
]


def _valor(linha, chave, padrao=""):
    try:
        valor = linha[chave]
        return valor if valor is not None else padrao
    except Exception:
        return padrao


def montar_relatorio(linhas, modo: str, perfil: str, data_inicio: str, data_fim: str) -> str:
    linhas = list(linhas)
    saida = [
        "CORTEX REVIEW v1.0",
        f"Modo: {modo}",
        f"Perfil: {perfil}",
        f"Período analisado: {data_inicio} a {data_fim}",
        f"Itens novos recomendados: {len(linhas)}",
        "",
        "Eixo: decisão + dinheiro + gestão + tecnologia + execução.",
        "Regra: recomendações sem limite fixo; entram todos os itens acima da nota mínima.",
        "",
    ]

    for idioma, categoria, idioma_rotulo, categoria_rotulo in ORDEM_SECOES:
        secao = [linha for linha in linhas if _valor(linha, "idioma") == idioma and _valor(linha, "categoria") == categoria]
        saida += ["=" * 80, f"IDIOMA: {idioma_rotulo}", f"CATEGORIA: {categoria_rotulo}", "=" * 80, ""]
        if not secao:
            saida += ["Nenhum item novo recomendado nesta seção.", ""]
            continue

        for indice, linha in enumerate(secao, 1):
            saida += [
                f"{indice}. Título: {_valor(linha, 'titulo')}",
                f"Autor(es): {_valor(linha, 'autores', 'Autor não identificado')}",
                f"Data de publicação: {_valor(linha, 'data_publicacao', 'Data não identificada')}",
                f"Fonte: {_valor(linha, 'fonte')}",
                f"Categoria: {_valor(linha, 'categoria')}",
                f"Idioma informado: {_valor(linha, 'idioma')}",
                f"Alfabeto do título: {_valor(linha, 'alfabeto_titulo', 'não identificado')}",
                f"Tema: {_valor(linha, 'rotulo_tema_pt')}",
                f"Relevância final: {_valor(linha, 'pontuacao_relevancia', 'N/A')}/100",
                f"Pontuação local: {_valor(linha, 'pontuacao_local', 'N/A')}/100",
                f"Prioridade: {_valor(linha, 'nivel_prioridade', 'Não definida')}",
                f"Densidade técnica: {_valor(linha, 'densidade_tecnica', 'Não definida')}",
                f"Risco de ser genérico: {_valor(linha, 'risco_generico', 'Não definido')}",
                f"Status LLM: {_valor(linha, 'status_curadoria_llm', 'Não informado')}",
                f"Flag Kindle: {'Sim' if _valor(linha, 'existe_na_biblioteca', 0) else 'Não'}",
                f"Título Kindle relacionado: {_valor(linha, 'titulo_kindle_referencia', 'Nenhum')}",
                f"Lacuna que preenche: {_valor(linha, 'lacuna_preenchida', 'Não informada')}",
                "",
                "Resumo em português:",
                _valor(linha, "resumo_pt", "Resumo não disponível."),
                "",
                "Por que entrou na lista:",
                _valor(linha, "motivo_relevancia", "Motivo não informado."),
                "",
                "Aplicação prática:",
                _valor(linha, "aplicacao_pratica", "Aplicação não informada."),
                "",
                "Por que ler agora:",
                _valor(linha, "motivo_para_ler_agora", "Motivo não informado."),
                "",
                f"DOI: {_valor(linha, 'doi', '')}",
                f"ISBN: {_valor(linha, 'isbn', '')}",
                f"Link: {_valor(linha, 'url', 'Não disponível')}",
                "-" * 80,
                "",
            ]
    return "\n".join(saida)


def salvar_relatorio(pasta_relatorios: Path, conteudo: str, modo: str) -> Path:
    pasta_relatorios.mkdir(parents=True, exist_ok=True)
    caminho = pasta_relatorios / f"cortex_review_v1_0_{modo}_{carimbo_agora()}.txt"
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho
