from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


RAIZ_PROJETO = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Configuracao:
    raiz_projeto: Path
    caminho_banco: Path
    pasta_relatorios: Path
    pasta_logs: Path
    caminho_temas: Path
    caminho_biblioteca_kindle: Path
    prompt_triagem_lote: Path
    prompt_decisao_sonnet: Path
    prompt_resumo_top10: Path

    chave_api_anthropic: str | None
    modelo_claude_rapido: str
    modelo_claude_final: str

    usar_prompt_cache: bool
    usar_token_counting: bool
    usar_triagem_em_lote: bool
    tamanho_lote_triagem: int
    max_itens_sonnet: int
    max_resumos_completos: int
    max_tokens_entrada_item: int
    max_tokens_saida_triagem: int
    max_tokens_saida_decisao: int
    max_tokens_saida_resumo_completo: int
    versao_prompt: str
    pontuacao_minima_resumo_completo: int
    max_chamadas_sonnet_duro: int
    cache_descartados_dias: int

    rodar_precheck_antes_da_coleta: bool
    precheck_timeout: int
    precheck_desativar_fonte_com_falha: bool
    precheck_testar_email: bool

    fonte_limite_erros_consecutivos: int
    fonte_cooldown_segundos: int
    fonte_reprocessar_pendencias: bool
    fonte_max_tentativas_pendencia: int

    usar_batch_api: bool
    pasta_lotes: Path

    email_openalex: str | None
    chave_api_openalex: str | None
    chave_api_semantic_scholar: str | None
    chave_api_google_books: str | None

    envio_email_ativado: bool
    servidor_smtp: str
    porta_smtp: int
    usuario_email: str | None
    senha_app_email: str | None
    email_remetente: str | None
    email_destinatario: str | None
    timeout_smtp: int

    max_resultados_por_fonte: int
    pontuacao_local_minima: int
    pontuacao_haiku_minima: int
    pontuacao_sonnet_minima: int
    pontuacao_final_minima_relatorio: int
    max_finalistas_por_execucao: int
    limite_triagem_claude: int
    timeout_requisicao: int

    ativar_google_books: bool
    ativar_open_library: bool
    ativar_openalex: bool
    ativar_crossref: bool
    ativar_semantic_scholar: bool
    ativar_arxiv: bool
    ativar_doaj: bool
    log_progresso: bool

    ativar_hard_scifi: bool
    percentual_maximo_hard_scifi: int

    gerar_painel_no_pipeline: bool
    painel_paginacao: int


def _booleano(valor: str | None, padrao: bool = False) -> bool:
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "yes", "sim", "s"}


def _limpar_senha(valor: str | None) -> str | None:
    """Remove espaços invisíveis (NBSP, zero-width) e espaços comuns de app passwords."""
    if not valor:
        return None
    invisiveis = ["\xa0", "​", "‌", "‍", "﻿", " ", "\t", "\r", "\n"]
    limpo = valor
    for caractere in invisiveis:
        limpo = limpo.replace(caractere, "")
    return limpo or None


def carregar_configuracao() -> Configuracao:
    load_dotenv(RAIZ_PROJETO / ".env")

    return Configuracao(
        raiz_projeto=RAIZ_PROJETO,
        caminho_banco=RAIZ_PROJETO / os.getenv("CAMINHO_BANCO", "dados/banco/cortex_review.db"),
        pasta_relatorios=RAIZ_PROJETO / os.getenv("PASTA_RELATORIOS", "dados/relatorios_txt"),
        pasta_logs=RAIZ_PROJETO / os.getenv("PASTA_LOGS", "dados/logs"),
        caminho_temas=RAIZ_PROJETO / "config" / "temas.yaml",
        caminho_biblioteca_kindle=RAIZ_PROJETO / os.getenv("CAMINHO_BIBLIOTECA_KINDLE", "biblioteca/livros_kindle.txt"),
        prompt_triagem_lote=RAIZ_PROJETO / "prompts" / "triagem_lote.txt",
        prompt_decisao_sonnet=RAIZ_PROJETO / "prompts" / "decisao_sonnet.txt",
        prompt_resumo_top10=RAIZ_PROJETO / "prompts" / "resumo_completo_top10.txt",

        chave_api_anthropic=os.getenv("CHAVE_API_ANTHROPIC") or None,
        modelo_claude_rapido=os.getenv("MODELO_CLAUDE_RAPIDO", "claude-haiku-4-5"),
        modelo_claude_final=os.getenv("MODELO_CLAUDE_FINAL", "claude-sonnet-4-6"),

        usar_prompt_cache=_booleano(os.getenv("USAR_PROMPT_CACHE"), True),
        usar_token_counting=_booleano(os.getenv("USAR_TOKEN_COUNTING"), False),
        usar_triagem_em_lote=_booleano(os.getenv("USAR_TRIAGEM_EM_LOTE"), True),
        tamanho_lote_triagem=int(os.getenv("TAMANHO_LOTE_TRIAGEM", "20")),
        max_itens_sonnet=int(os.getenv("MAX_ITENS_SONNET", "0")),
        max_resumos_completos=int(os.getenv("MAX_RESUMOS_COMPLETOS", "15")),
        max_tokens_entrada_item=int(os.getenv("MAX_TOKENS_ENTRADA_ITEM", "3500")),
        max_tokens_saida_triagem=int(os.getenv("MAX_TOKENS_SAIDA_TRIAGEM", "4000")),
        max_tokens_saida_decisao=int(os.getenv("MAX_TOKENS_SAIDA_DECISAO", "1000")),
        max_tokens_saida_resumo_completo=int(os.getenv("MAX_TOKENS_SAIDA_RESUMO_COMPLETO", "1100")),
        versao_prompt=os.getenv("VERSAO_PROMPT", "2026-04-27-v1.0"),
        pontuacao_minima_resumo_completo=int(os.getenv("PONTUACAO_MINIMA_RESUMO_COMPLETO", "85")),
        max_chamadas_sonnet_duro=int(os.getenv("MAX_CHAMADAS_SONNET_DURO", "0")),
        cache_descartados_dias=int(os.getenv("CACHE_DESCARTADOS_DIAS", "120")),

        rodar_precheck_antes_da_coleta=_booleano(os.getenv("RODAR_PRECHECK_ANTES_DA_COLETA"), True),
        precheck_timeout=int(os.getenv("PRECHECK_TIMEOUT", "10")),
        precheck_desativar_fonte_com_falha=_booleano(os.getenv("PRECHECK_DESATIVAR_FONTE_COM_FALHA"), True),
        precheck_testar_email=_booleano(os.getenv("PRECHECK_TESTAR_EMAIL"), False),

        fonte_limite_erros_consecutivos=int(os.getenv("FONTE_LIMITE_ERROS_CONSECUTIVOS", "3")),
        fonte_cooldown_segundos=int(os.getenv("FONTE_COOLDOWN_SEGUNDOS", "180")),
        fonte_reprocessar_pendencias=_booleano(os.getenv("FONTE_REPROCESSAR_PENDENCIAS"), True),
        fonte_max_tentativas_pendencia=int(os.getenv("FONTE_MAX_TENTATIVAS_PENDENCIA", "10")),

        usar_batch_api=_booleano(os.getenv("USAR_BATCH_API"), False),
        pasta_lotes=RAIZ_PROJETO / os.getenv("PASTA_LOTES", "dados/lotes"),

        email_openalex=os.getenv("EMAIL_OPENALEX") or None,
        chave_api_openalex=os.getenv("CHAVE_API_OPENALEX") or None,
        chave_api_semantic_scholar=os.getenv("CHAVE_API_SEMANTIC_SCHOLAR") or None,
        chave_api_google_books=os.getenv("CHAVE_API_GOOGLE_BOOKS") or None,

        envio_email_ativado=_booleano(os.getenv("ENVIO_EMAIL_ATIVADO"), True),
        servidor_smtp=os.getenv("SERVIDOR_SMTP", "smtp.gmail.com"),
        porta_smtp=int(os.getenv("PORTA_SMTP", "465")),
        usuario_email=os.getenv("USUARIO_EMAIL") or None,
        senha_app_email=_limpar_senha(os.getenv("SENHA_APP_EMAIL")),
        email_remetente=os.getenv("EMAIL_REMETENTE") or os.getenv("USUARIO_EMAIL") or None,
        email_destinatario=os.getenv("EMAIL_DESTINATARIO") or None,
        timeout_smtp=int(os.getenv("TIMEOUT_SMTP", "30")),

        max_resultados_por_fonte=int(os.getenv("MAX_RESULTADOS_POR_FONTE", "20")),
        pontuacao_local_minima=int(os.getenv("PONTUACAO_LOCAL_MINIMA", "55")),
        pontuacao_haiku_minima=int(os.getenv("PONTUACAO_HAIKU_MINIMA", "65")),
        pontuacao_sonnet_minima=int(os.getenv("PONTUACAO_SONNET_MINIMA", "80")),
        pontuacao_final_minima_relatorio=int(os.getenv("PONTUACAO_FINAL_MINIMA_RELATORIO", "75")),
        max_finalistas_por_execucao=int(os.getenv("MAX_FINALISTAS_POR_EXECUCAO", "0")),
        limite_triagem_claude=int(os.getenv("LIMITE_TRIAGEM_CLAUDE", "40")),
        timeout_requisicao=int(os.getenv("TIMEOUT_REQUISICAO", "30")),

        ativar_google_books=_booleano(os.getenv("ATIVAR_GOOGLE_BOOKS"), True),
        ativar_open_library=_booleano(os.getenv("ATIVAR_OPEN_LIBRARY"), True),
        ativar_openalex=_booleano(os.getenv("ATIVAR_OPENALEX"), True),
        ativar_crossref=_booleano(os.getenv("ATIVAR_CROSSREF"), True),
        ativar_semantic_scholar=_booleano(os.getenv("ATIVAR_SEMANTIC_SCHOLAR"), False),
        ativar_arxiv=_booleano(os.getenv("ATIVAR_ARXIV"), True),
        ativar_doaj=_booleano(os.getenv("ATIVAR_DOAJ"), False),
        log_progresso=_booleano(os.getenv("LOG_PROGRESSO"), True),

        ativar_hard_scifi=_booleano(os.getenv("ATIVAR_HARD_SCIFI"), True),
        percentual_maximo_hard_scifi=int(os.getenv("PERCENTUAL_MAXIMO_HARD_SCIFI", "15")),

        gerar_painel_no_pipeline=_booleano(os.getenv("GERAR_PAINEL_NO_PIPELINE"), True),
        painel_paginacao=int(os.getenv("PAINEL_PAGINACAO", "60")),
    )


def carregar_temas(configuracao: Configuracao) -> dict[str, Any]:
    with configuracao.caminho_temas.open("r", encoding="utf-8") as arquivo:
        return yaml.safe_load(arquivo)
