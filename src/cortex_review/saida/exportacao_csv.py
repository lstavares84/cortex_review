from __future__ import annotations

import csv
from pathlib import Path
from cortex_review.util.texto import carimbo_agora


_LIMITE_ARQUIVOS_HISTORICO = 8


def exportar_base_csv(linhas, pasta_saida: Path) -> Path:
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho = pasta_saida / f"cortex_review_base_{carimbo_agora()}.csv"
    campos = [
        "id", "titulo", "autores", "data_publicacao", "idioma", "categoria", "fonte",
        "url", "doi", "isbn", "rotulo_tema_pt", "prioridade", "pontuacao_local",
        "motivo_local", "pontuacao_triagem", "motivo_triagem", "pontuacao_relevancia",
        "motivo_relevancia", "nivel_prioridade", "hard_scifi", "existe_na_biblioteca",
        "titulo_kindle_referencia", "motivo_biblioteca", "nivel_redundancia",
        "alfabeto_titulo", "alerta_idioma", "lacuna_preenchida", "status_curadoria_llm",
        "modelo_llm_usado", "versao_prompt", "erro_llm", "tokens_estimados_entrada",
        "descartar", "justificativa_descarte", "resumo_pt", "primeiro_registro_em",
        "exibido_primeira_vez_em", "quantidade_exibicoes", "lido_em", "ignorado_em",
    ]
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, delimiter=";", extrasaction="ignore")
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({campo: linha[campo] for campo in campos if campo in linha.keys()})

    _rotacionar_historico(pasta_saida)
    return caminho


def _rotacionar_historico(pasta: Path) -> None:
    """Mantém apenas os ``_LIMITE_ARQUIVOS_HISTORICO`` CSVs mais recentes."""
    try:
        arquivos = sorted(pasta.glob("cortex_review_base_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return
    for antigo in arquivos[_LIMITE_ARQUIVOS_HISTORICO:]:
        try:
            antigo.unlink()
        except OSError:
            continue
