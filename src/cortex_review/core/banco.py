from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable

from .modelos import ItemConhecimento
from cortex_review.util.texto import criar_hash_deduplicacao, normalizar_texto, normalizar_titulo_dedup


ESQUEMA = """
CREATE TABLE IF NOT EXISTS itens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hash_deduplicacao TEXT UNIQUE NOT NULL,
    titulo TEXT NOT NULL,
    titulo_normalizado TEXT NOT NULL,
    titulo_normalizado_dedup TEXT,
    autores TEXT,
    data_publicacao TEXT,
    idioma TEXT,
    categoria TEXT,
    fonte TEXT,
    url TEXT,
    doi TEXT,
    isbn TEXT,
    id_tema TEXT,
    rotulo_tema_pt TEXT,
    prioridade TEXT,
    resumo_original TEXT,
    alfabeto_titulo TEXT,
    alerta_idioma TEXT,

    pontuacao_local INTEGER,
    motivo_local TEXT,
    pontuacao_triagem INTEGER,
    passou_triagem INTEGER,
    motivo_triagem TEXT,

    resumo_pt TEXT,
    pontuacao_relevancia INTEGER,
    motivo_relevancia TEXT,
    aplicacao_pratica TEXT,
    conexao_com_usuario TEXT,
    nivel_prioridade TEXT,
    tipos_de_valor TEXT,
    densidade_tecnica TEXT,
    risco_generico TEXT,
    hard_scifi INTEGER DEFAULT 0,
    existe_na_biblioteca INTEGER DEFAULT 0,
    nivel_redundancia TEXT,
    titulo_kindle_referencia TEXT,
    motivo_biblioteca TEXT,
    lacuna_preenchida TEXT,
    motivo_para_ler_agora TEXT,
    perguntas_respondidas TEXT,
    descartar INTEGER DEFAULT 0,
    justificativa_descarte TEXT,

    status_curadoria_llm TEXT DEFAULT 'nao_analisado',
    modelo_llm_usado TEXT,
    versao_prompt TEXT,
    analisado_por_llm_em TEXT,
    erro_llm TEXT,
    tentativas_llm INTEGER DEFAULT 0,
    tokens_estimados_entrada INTEGER,

    primeiro_registro_em TEXT NOT NULL,
    ultima_verificacao_em TEXT NOT NULL,
    exibido_primeira_vez_em TEXT,
    quantidade_exibicoes INTEGER DEFAULT 0,
    bruto_json TEXT,
    lido_em TEXT,
    ignorado_em TEXT
);

CREATE TABLE IF NOT EXISTS execucoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    modo TEXT NOT NULL,
    perfil TEXT NOT NULL,
    inicio_em TEXT NOT NULL,
    fim_em TEXT,
    data_inicio_busca TEXT,
    data_fim_busca TEXT,
    quantidade_coletada INTEGER DEFAULT 0,
    quantidade_mantida_filtro_local INTEGER DEFAULT 0,
    quantidade_inserida INTEGER DEFAULT 0,
    quantidade_exibida INTEGER DEFAULT 0,
    caminho_relatorio TEXT,
    observacoes TEXT
);

CREATE INDEX IF NOT EXISTS idx_itens_hash ON itens(hash_deduplicacao);
CREATE INDEX IF NOT EXISTS idx_itens_titulo_dedup ON itens(titulo_normalizado_dedup);
CREATE INDEX IF NOT EXISTS idx_itens_curadoria ON itens(status_curadoria_llm, versao_prompt);
CREATE INDEX IF NOT EXISTS idx_itens_exibicao ON itens(exibido_primeira_vez_em);
CREATE INDEX IF NOT EXISTS idx_itens_descartar ON itens(descartar, versao_prompt);
"""


# Status que representam um veredito Claude conclusivo (positivo OU negativo).
# São esses que devem ser respeitados pelo cache para evitar reanálise.
STATUS_VEREDITO_CLAUDE = (
    "analisado",
    "sonnet_decisao_ok",
    "sonnet_resumo_ok",
    "descartado_haiku",
    "descartado_kindle",
    "descartado_filtro_local",
    "monitorar_sem_sonnet",
)


def conectar(caminho_banco: Path) -> sqlite3.Connection:
    caminho_banco.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho_banco)
    conexao.row_factory = sqlite3.Row
    conexao.executescript(ESQUEMA)
    _migrar_colunas(conexao)
    return conexao


def _migrar_colunas(conexao: sqlite3.Connection) -> None:
    colunas = {linha["name"] for linha in conexao.execute("PRAGMA table_info(itens)").fetchall()}
    novas = {
        "titulo_normalizado_dedup": "TEXT",
        "alfabeto_titulo": "TEXT",
        "alerta_idioma": "TEXT",
        "titulo_kindle_referencia": "TEXT",
        "motivo_biblioteca": "TEXT",
        "status_curadoria_llm": "TEXT DEFAULT 'nao_analisado'",
        "modelo_llm_usado": "TEXT",
        "versao_prompt": "TEXT",
        "analisado_por_llm_em": "TEXT",
        "erro_llm": "TEXT",
        "tentativas_llm": "INTEGER DEFAULT 0",
        "tokens_estimados_entrada": "INTEGER",
        "perguntas_respondidas": "TEXT",
        "lido_em": "TEXT",
        "ignorado_em": "TEXT",
    }
    for coluna, tipo in novas.items():
        if coluna not in colunas:
            conexao.execute(f"ALTER TABLE itens ADD COLUMN {coluna} {tipo}")
    conexao.commit()


def iniciar_execucao(conexao: sqlite3.Connection, modo: str, perfil: str, data_inicio: str, data_fim: str) -> int:
    cursor = conexao.execute(
        "INSERT INTO execucoes(modo, perfil, inicio_em, data_inicio_busca, data_fim_busca) VALUES (?, ?, ?, ?, ?)",
        (modo, perfil, datetime.now().isoformat(timespec="seconds"), data_inicio, data_fim),
    )
    conexao.commit()
    return int(cursor.lastrowid)


def finalizar_execucao(conexao: sqlite3.Connection, id_execucao: int, coletados: int, mantidos: int, inseridos: int, exibidos: int, caminho_relatorio: str | None, observacoes: str = "") -> None:
    conexao.execute(
        """
        UPDATE execucoes
        SET fim_em=?, quantidade_coletada=?, quantidade_mantida_filtro_local=?,
            quantidade_inserida=?, quantidade_exibida=?, caminho_relatorio=?, observacoes=?
        WHERE id=?
        """,
        (datetime.now().isoformat(timespec="seconds"), coletados, mantidos, inseridos, exibidos, caminho_relatorio, observacoes, id_execucao),
    )
    conexao.commit()


def obter_data_ultima_execucao(conexao: sqlite3.Connection) -> str | None:
    linha = conexao.execute("SELECT data_fim_busca FROM execucoes WHERE fim_em IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    return linha["data_fim_busca"] if linha else None


def obter_fim_ultima_execucao(conexao: sqlite3.Connection) -> str | None:
    linha = conexao.execute("SELECT fim_em FROM execucoes WHERE fim_em IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    return linha["fim_em"] if linha else None


def item_ja_analisado(
    conexao: sqlite3.Connection,
    hash_deduplicacao: str,
    versao_prompt: str,
    cache_descartados_dias: int = 120,
) -> sqlite3.Row | None:
    """Retorna item cacheado se já houve veredito conclusivo (positivo OU negativo)
    para o mesmo hash e versão de prompt.

    Vereditos negativos são respeitados por até ``cache_descartados_dias`` dias
    para evitar reanálise pelo Claude. Vereditos positivos não expiram.
    """
    placeholders = ",".join("?" for _ in STATUS_VEREDITO_CLAUDE)
    limite_descartado = (datetime.now() - timedelta(days=max(1, cache_descartados_dias))).isoformat(timespec="seconds")
    parametros = (hash_deduplicacao, versao_prompt, *STATUS_VEREDITO_CLAUDE, limite_descartado)
    return conexao.execute(
        f"""
        SELECT * FROM itens
        WHERE hash_deduplicacao = ?
          AND versao_prompt = ?
          AND status_curadoria_llm IN ({placeholders})
          AND (
            COALESCE(descartar, 0) = 0
            OR analisado_por_llm_em >= ?
          )
        """,
        parametros,
    ).fetchone()


def aplicar_cache_em_item(item: ItemConhecimento, linha: sqlite3.Row) -> ItemConhecimento:
    for attr, col in [
        ("resumo_pt", "resumo_pt"), ("pontuacao_relevancia", "pontuacao_relevancia"), ("motivo_relevancia", "motivo_relevancia"),
        ("aplicacao_pratica", "aplicacao_pratica"), ("conexao_com_usuario", "conexao_com_usuario"), ("nivel_prioridade", "nivel_prioridade"),
        ("densidade_tecnica", "densidade_tecnica"), ("risco_generico", "risco_generico"), ("nivel_redundancia", "nivel_redundancia"),
        ("titulo_kindle_referencia", "titulo_kindle_referencia"), ("motivo_biblioteca", "motivo_biblioteca"),
        ("lacuna_preenchida", "lacuna_preenchida"), ("motivo_para_ler_agora", "motivo_para_ler_agora"),
        ("justificativa_descarte", "justificativa_descarte"),
    ]:
        setattr(item, attr, linha[col])
    item.tipos_de_valor = (linha["tipos_de_valor"] or "").split(",") if linha["tipos_de_valor"] else []
    item.perguntas_respondidas = (linha["perguntas_respondidas"] or "").split("|") if linha["perguntas_respondidas"] else []
    item.hard_scifi = bool(linha["hard_scifi"])
    item.existe_na_biblioteca = bool(linha["existe_na_biblioteca"])
    item.descartar = bool(linha["descartar"])
    # Preserva o status original do veredito para distinguir cache positivo
    # ("sonnet_decisao_ok") de cache negativo ("descartado_haiku" etc.).
    item.status_curadoria_llm = f"cache:{linha['status_curadoria_llm']}"
    return item


def inserir_ou_atualizar_item(conexao: sqlite3.Connection, item: ItemConhecimento, bruto_json: str = "") -> tuple[bool, int]:
    item.hash_deduplicacao = item.hash_deduplicacao or criar_hash_deduplicacao(item.titulo, item.autores, item.data_publicacao, item.doi, item.isbn)
    item.titulo_normalizado_dedup = item.titulo_normalizado_dedup or normalizar_titulo_dedup(item.titulo)
    existente = conexao.execute("SELECT id FROM itens WHERE hash_deduplicacao = ?", (item.hash_deduplicacao,)).fetchone()
    agora = datetime.now().isoformat(timespec="seconds")
    status_persistido = item.status_curadoria_llm or "nao_analisado"
    if status_persistido.startswith("cache:"):
        status_persistido = status_persistido.split(":", 1)[1]
    analisado_em = agora if status_persistido in STATUS_VEREDITO_CLAUDE or status_persistido == "fallback_local" else None

    dados = (
        agora, item.titulo_normalizado_dedup, item.alfabeto_titulo, item.alerta_idioma,
        item.pontuacao_local, item.motivo_local, item.pontuacao_triagem, int(bool(item.passou_triagem)) if item.passou_triagem is not None else None,
        item.motivo_triagem, item.resumo_pt, item.pontuacao_relevancia, item.motivo_relevancia,
        item.aplicacao_pratica, item.conexao_com_usuario, item.nivel_prioridade, ",".join(item.tipos_de_valor),
        item.densidade_tecnica, item.risco_generico, int(item.hard_scifi), int(item.existe_na_biblioteca),
        item.nivel_redundancia, item.titulo_kindle_referencia, item.motivo_biblioteca, item.lacuna_preenchida,
        item.motivo_para_ler_agora, "|".join(item.perguntas_respondidas), int(item.descartar), item.justificativa_descarte,
        status_persistido, item.modelo_llm_usado, item.versao_prompt, analisado_em, item.erro_llm,
        item.tentativas_llm, item.tokens_estimados_entrada, item.hash_deduplicacao
    )

    if existente:
        conexao.execute(
            """
            UPDATE itens SET
                ultima_verificacao_em=?, titulo_normalizado_dedup=COALESCE(?, titulo_normalizado_dedup),
                alfabeto_titulo=COALESCE(?, alfabeto_titulo), alerta_idioma=COALESCE(?, alerta_idioma),
                pontuacao_local=?, motivo_local=?, pontuacao_triagem=?, passou_triagem=?, motivo_triagem=?,
                resumo_pt=COALESCE(?, resumo_pt), pontuacao_relevancia=COALESCE(?, pontuacao_relevancia),
                motivo_relevancia=COALESCE(?, motivo_relevancia), aplicacao_pratica=COALESCE(?, aplicacao_pratica),
                conexao_com_usuario=COALESCE(?, conexao_com_usuario), nivel_prioridade=COALESCE(?, nivel_prioridade),
                tipos_de_valor=COALESCE(?, tipos_de_valor), densidade_tecnica=COALESCE(?, densidade_tecnica),
                risco_generico=COALESCE(?, risco_generico), hard_scifi=?, existe_na_biblioteca=?,
                nivel_redundancia=COALESCE(?, nivel_redundancia), titulo_kindle_referencia=COALESCE(?, titulo_kindle_referencia),
                motivo_biblioteca=COALESCE(?, motivo_biblioteca), lacuna_preenchida=COALESCE(?, lacuna_preenchida),
                motivo_para_ler_agora=COALESCE(?, motivo_para_ler_agora), perguntas_respondidas=COALESCE(?, perguntas_respondidas),
                descartar=?, justificativa_descarte=COALESCE(?, justificativa_descarte),
                status_curadoria_llm=?, modelo_llm_usado=COALESCE(?, modelo_llm_usado),
                versao_prompt=COALESCE(?, versao_prompt), analisado_por_llm_em=COALESCE(?, analisado_por_llm_em),
                erro_llm=?, tentativas_llm=COALESCE(?, tentativas_llm),
                tokens_estimados_entrada=COALESCE(?, tokens_estimados_entrada)
            WHERE hash_deduplicacao=?
            """,
            dados,
        )
        conexao.commit()
        return False, int(existente["id"])

    cursor = conexao.execute(
        """
        INSERT INTO itens(
            hash_deduplicacao, titulo, titulo_normalizado, titulo_normalizado_dedup, autores, data_publicacao, idioma, categoria,
            fonte, url, doi, isbn, id_tema, rotulo_tema_pt, prioridade, resumo_original, alfabeto_titulo, alerta_idioma,
            pontuacao_local, motivo_local, pontuacao_triagem, passou_triagem, motivo_triagem,
            resumo_pt, pontuacao_relevancia, motivo_relevancia, aplicacao_pratica, conexao_com_usuario,
            nivel_prioridade, tipos_de_valor, densidade_tecnica, risco_generico, hard_scifi,
            existe_na_biblioteca, nivel_redundancia, titulo_kindle_referencia, motivo_biblioteca, lacuna_preenchida, motivo_para_ler_agora,
            perguntas_respondidas, descartar, justificativa_descarte,
            status_curadoria_llm, modelo_llm_usado, versao_prompt, analisado_por_llm_em,
            erro_llm, tentativas_llm, tokens_estimados_entrada,
            primeiro_registro_em, ultima_verificacao_em, bruto_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            item.hash_deduplicacao, item.titulo, normalizar_texto(item.titulo), item.titulo_normalizado_dedup, item.autores_texto,
            item.data_publicacao, item.idioma, item.categoria, item.fonte, item.url, item.doi, item.isbn, item.id_tema,
            item.rotulo_tema_pt, item.prioridade, item.resumo_original, item.alfabeto_titulo, item.alerta_idioma,
            item.pontuacao_local, item.motivo_local, item.pontuacao_triagem, int(bool(item.passou_triagem)) if item.passou_triagem is not None else None,
            item.motivo_triagem, item.resumo_pt, item.pontuacao_relevancia, item.motivo_relevancia,
            item.aplicacao_pratica, item.conexao_com_usuario, item.nivel_prioridade, ",".join(item.tipos_de_valor),
            item.densidade_tecnica, item.risco_generico, int(item.hard_scifi), int(item.existe_na_biblioteca),
            item.nivel_redundancia, item.titulo_kindle_referencia, item.motivo_biblioteca, item.lacuna_preenchida,
            item.motivo_para_ler_agora, "|".join(item.perguntas_respondidas), int(item.descartar), item.justificativa_descarte,
            status_persistido, item.modelo_llm_usado, item.versao_prompt, analisado_em,
            item.erro_llm, item.tentativas_llm, item.tokens_estimados_entrada,
            agora, agora, bruto_json,
        ),
    )
    conexao.commit()
    return True, int(cursor.lastrowid)


def buscar_itens_nao_exibidos(conexao: sqlite3.Connection, pontuacao_minima: int) -> list[sqlite3.Row]:
    return conexao.execute(
        """
        SELECT * FROM itens
        WHERE exibido_primeira_vez_em IS NULL
          AND descartar = 0
          AND existe_na_biblioteca = 0
          AND ignorado_em IS NULL
          AND COALESCE(pontuacao_relevancia, 0) >= ?
        ORDER BY
          pontuacao_relevancia DESC,
          CASE prioridade WHEN 'nucleo' THEN 1 WHEN 'alavanca' THEN 2 WHEN 'comando' THEN 3 WHEN 'expansao' THEN 4 WHEN 'criativo' THEN 5 ELSE 9 END,
          data_publicacao DESC
        """,
        (pontuacao_minima,),
    ).fetchall()


def marcar_como_exibido(conexao: sqlite3.Connection, ids: Iterable[int]) -> None:
    ids = list(ids)
    if not ids:
        return
    agora = datetime.now().isoformat(timespec="seconds")
    conexao.executemany(
        """
        UPDATE itens
        SET exibido_primeira_vez_em = COALESCE(exibido_primeira_vez_em, ?),
            quantidade_exibicoes = quantidade_exibicoes + 1
        WHERE id = ?
        """,
        [(agora, id_item) for id_item in ids],
    )
    conexao.commit()


def marcar_como_lido(conexao: sqlite3.Connection, id_item: int) -> None:
    conexao.execute(
        "UPDATE itens SET lido_em = COALESCE(lido_em, ?) WHERE id = ?",
        (datetime.now().isoformat(timespec="seconds"), id_item),
    )
    conexao.commit()


def marcar_como_ignorado(conexao: sqlite3.Connection, id_item: int) -> None:
    conexao.execute(
        "UPDATE itens SET ignorado_em = COALESCE(ignorado_em, ?) WHERE id = ?",
        (datetime.now().isoformat(timespec="seconds"), id_item),
    )
    conexao.commit()


def exportar_todas_linhas(conexao: sqlite3.Connection) -> list[sqlite3.Row]:
    rows = conexao.execute(
        "SELECT * FROM itens ORDER BY COALESCE(pontuacao_relevancia, pontuacao_local) DESC, primeiro_registro_em DESC"
    ).fetchall()
    vistos: set[str] = set()
    resultado: list[sqlite3.Row] = []
    for row in rows:
        chave = (row["titulo_normalizado_dedup"] or "").strip()
        if chave and chave in vistos:
            continue
        if chave:
            vistos.add(chave)
        resultado.append(row)
    return resultado
