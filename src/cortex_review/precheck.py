from __future__ import annotations

import smtplib
import sqlite3
from dataclasses import dataclass, field
from typing import Any

import requests

from cortex_review.configuracao import Configuracao
from cortex_review.llm.cliente_claude import ClienteClaude, ClaudeIndisponivel
from cortex_review.util.seguranca import mascarar_segredos


@dataclass
class ResultadoCheck:
    nome: str
    ok: bool
    mensagem: str
    critico: bool = False
    dados: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResultadoPrecheck:
    ambiente_ok: bool
    claude_ok: bool
    fontes_aprovadas: set[str]
    checks: list[ResultadoCheck]
    claude_motivo: str | None = None

    def resumo_texto(self) -> str:
        linhas = [
            "CORTEX REVIEW PRECHECK",
            f"Ambiente OK: {self.ambiente_ok}",
            f"Claude OK: {self.claude_ok}",
            f"Fontes aprovadas: {', '.join(sorted(self.fontes_aprovadas)) if self.fontes_aprovadas else 'nenhuma'}",
        ]
        if self.claude_motivo:
            linhas.append(f"Claude motivo: {self.claude_motivo}")
        linhas.append("")
        for check in self.checks:
            status = "OK" if check.ok else "FALHA"
            critico = " | CRITICO" if check.critico else ""
            linhas.append(f"[{status}{critico}] {check.nome}: {check.mensagem}")
        return "\n".join(linhas)


def executar_precheck(configuracao: Configuracao, testar_claude: bool = True, testar_fontes: bool = True, testar_email: bool | None = None) -> ResultadoPrecheck:
    checks: list[ResultadoCheck] = []
    fontes_aprovadas: set[str] = set()
    claude_ok = False
    claude_motivo = None
    testar_email = configuracao.precheck_testar_email if testar_email is None else testar_email
    checks.extend(_precheck_ambiente(configuracao))
    if testar_claude:
        claude_ok, claude_motivo, checks_claude = _precheck_claude(configuracao)
        checks.extend(checks_claude)
    else:
        checks.append(ResultadoCheck("Claude", False, "Teste Claude ignorado por configuração."))
    if testar_fontes:
        for check in _precheck_fontes(configuracao):
            checks.append(check)
            if check.ok and check.dados.get("fonte"):
                fontes_aprovadas.add(check.dados["fonte"])
    if testar_email and configuracao.envio_email_ativado:
        checks.append(_precheck_email(configuracao))
    elif configuracao.envio_email_ativado:
        checks.append(ResultadoCheck("Email", True, "Configuração de email não testada nesta rodada. PRECHECK_TESTAR_EMAIL=false."))
    ambiente_ok = not any(check.critico and not check.ok for check in checks)
    return ResultadoPrecheck(ambiente_ok, claude_ok, fontes_aprovadas, checks, claude_motivo)


def _precheck_ambiente(configuracao: Configuracao) -> list[ResultadoCheck]:
    checks: list[ResultadoCheck] = []
    env_path = configuracao.raiz_projeto / ".env"
    checks.append(ResultadoCheck(".env", env_path.exists(), "Arquivo .env encontrado." if env_path.exists() else "Arquivo .env não encontrado. Copie .env.example para .env.", critico=not env_path.exists()))
    for nome, pasta in [
        ("Pasta de relatórios", configuracao.pasta_relatorios),
        ("Pasta de logs", configuracao.pasta_logs),
        ("Pasta de lotes", configuracao.pasta_lotes),
        ("Pasta do banco", configuracao.caminho_banco.parent),
    ]:
        try:
            pasta.mkdir(parents=True, exist_ok=True)
            checks.append(ResultadoCheck(nome, True, f"OK: {pasta}"))
        except Exception as erro:
            checks.append(ResultadoCheck(nome, False, f"Falha ao criar/acessar {pasta}: {erro}", critico=True))
    try:
        configuracao.caminho_banco.parent.mkdir(parents=True, exist_ok=True)
        conexao = sqlite3.connect(configuracao.caminho_banco)
        conexao.execute("SELECT 1")
        conexao.close()
        checks.append(ResultadoCheck("SQLite", True, f"Banco acessível: {configuracao.caminho_banco}"))
    except Exception as erro:
        checks.append(ResultadoCheck("SQLite", False, f"Banco inacessível: {erro}", critico=True))
    if configuracao.caminho_biblioteca_kindle.exists():
        checks.append(ResultadoCheck("Biblioteca Kindle", True, f"Arquivo encontrado: {configuracao.caminho_biblioteca_kindle}"))
    else:
        checks.append(ResultadoCheck("Biblioteca Kindle", True, f"Arquivo não encontrado. O sistema seguirá sem comparação Kindle: {configuracao.caminho_biblioteca_kindle}"))
    return checks


def _precheck_claude(configuracao: Configuracao) -> tuple[bool, str | None, list[ResultadoCheck]]:
    checks: list[ResultadoCheck] = []
    if not configuracao.chave_api_anthropic:
        msg = "CHAVE_API_ANTHROPIC ausente. A execução seguirá com curadoria local."
        checks.append(ResultadoCheck("Claude API", False, msg))
        return False, msg, checks

    cliente = ClienteClaude(
        configuracao.chave_api_anthropic,
        timeout=configuracao.precheck_timeout,
        usar_prompt_cache=False,
        usar_token_counting=True,
        max_tentativas=2,
    )
    carga = {"teste": "ok"}
    prompt = "Responda somente JSON válido."
    try:
        tokens = cliente.contar_tokens(configuracao.modelo_claude_final, prompt, carga)
        checks.append(ResultadoCheck("Claude token counting Sonnet", True, f"OK. tokens={tokens}"))
    except ClaudeIndisponivel as erro:
        msg = f"Claude indisponível no token counting Sonnet: {mascarar_segredos(str(erro))}"
        checks.append(ResultadoCheck("Claude token counting Sonnet", False, msg))
        return False, msg, checks
    except Exception as erro:
        msg = f"Falha no token counting Sonnet: {mascarar_segredos(str(erro))}"
        checks.append(ResultadoCheck("Claude token counting Sonnet", False, msg))
        return False, msg, checks
    try:
        tokens = cliente.contar_tokens(configuracao.modelo_claude_rapido, prompt, carga)
        checks.append(ResultadoCheck("Claude token counting Haiku", True, f"OK. tokens={tokens}"))
    except Exception as erro:
        msg = f"Falha no modelo rápido Haiku: {mascarar_segredos(str(erro))}"
        checks.append(ResultadoCheck("Claude token counting Haiku", False, msg))
        return False, msg, checks
    if configuracao.usar_prompt_cache:
        try:
            cliente_cache = ClienteClaude(
                configuracao.chave_api_anthropic,
                timeout=configuracao.precheck_timeout,
                usar_prompt_cache=True,
                usar_token_counting=True,
                max_tentativas=2,
            )
            tokens = cliente_cache.contar_tokens(configuracao.modelo_claude_final, prompt, carga)
            checks.append(ResultadoCheck("Claude prompt cache", True, f"OK. tokens={tokens}"))
        except Exception as erro:
            checks.append(ResultadoCheck("Claude prompt cache", False, f"Prompt cache falhou. O sistema pode rodar sem cache: {mascarar_segredos(str(erro))}"))
    return True, None, checks


def _precheck_fontes(configuracao: Configuracao) -> list[ResultadoCheck]:
    checks = []
    if configuracao.ativar_google_books:
        params = {"q": "test", "maxResults": 1}
        if configuracao.chave_api_google_books:
            params["key"] = configuracao.chave_api_google_books
        checks.append(_check_http_json("Google Books", "https://www.googleapis.com/books/v1/volumes", params, "Google Books", configuracao.precheck_timeout))
    if configuracao.ativar_open_library:
        checks.append(_check_http_json("Open Library", "https://openlibrary.org/search.json", {"q": "industrial project management", "limit": 1}, "Open Library", configuracao.precheck_timeout))
    if configuracao.ativar_openalex:
        params = {"search": "industrial project management", "per-page": 1}
        if configuracao.email_openalex:
            params["mailto"] = configuracao.email_openalex
        headers = {"User-Agent": "cortex-review/1.1"}
        if configuracao.chave_api_openalex:
            headers["Authorization"] = f"Bearer {configuracao.chave_api_openalex}"
        checks.append(_check_http_json("OpenAlex", "https://api.openalex.org/works", params, "OpenAlex", configuracao.precheck_timeout, headers=headers))
    if configuracao.ativar_crossref:
        params = {"query": "industrial project management", "rows": 1}
        if configuracao.email_openalex:
            params["mailto"] = configuracao.email_openalex
        checks.append(_check_http_json("Crossref", "https://api.crossref.org/works", params, "Crossref", configuracao.precheck_timeout, headers={"User-Agent": "cortex-review/1.1"}))
    if configuracao.ativar_semantic_scholar:
        headers = {"User-Agent": "cortex-review/1.1"}
        if configuracao.chave_api_semantic_scholar:
            headers["x-api-key"] = configuracao.chave_api_semantic_scholar
        checks.append(_check_http_json("Semantic Scholar", "https://api.semanticscholar.org/graph/v1/paper/search", {"query": "industrial project management", "limit": 1, "fields": "title,year"}, "Semantic Scholar", configuracao.precheck_timeout, headers=headers))
    if configuracao.ativar_arxiv:
        checks.append(_check_http_text("arXiv", "https://export.arxiv.org/api/query", {"search_query": 'all:"project management"', "start": 0, "max_results": 1}, "arXiv", configuracao.precheck_timeout))
    if configuracao.ativar_doaj:
        checks.append(_check_http_json("DOAJ", "https://doaj.org/api/search/articles/project%20management", {"page": 1, "pageSize": 1}, "DOAJ", configuracao.precheck_timeout))
    return checks


def _check_http_json(nome, url, params, fonte, timeout, headers=None):
    try:
        r = requests.get(url, params=params, headers=headers or {}, timeout=timeout)
        if r.status_code >= 400:
            return ResultadoCheck(nome, False, f"HTTP {r.status_code}: {r.text[:200]}", dados={"fonte": fonte})
        r.json()
        return ResultadoCheck(nome, True, "API acessível.", dados={"fonte": fonte})
    except Exception as erro:
        return ResultadoCheck(nome, False, f"Falha no pré-check: {mascarar_segredos(str(erro))}", dados={"fonte": fonte})


def _check_http_text(nome, url, params, fonte, timeout, headers=None):
    try:
        r = requests.get(url, params=params, headers=headers or {}, timeout=timeout)
        if r.status_code >= 400:
            return ResultadoCheck(nome, False, f"HTTP {r.status_code}: {r.text[:200]}", dados={"fonte": fonte})
        if not r.text.strip():
            return ResultadoCheck(nome, False, "Resposta vazia.", dados={"fonte": fonte})
        return ResultadoCheck(nome, True, "API acessível.", dados={"fonte": fonte})
    except Exception as erro:
        return ResultadoCheck(nome, False, f"Falha no pré-check: {mascarar_segredos(str(erro))}", dados={"fonte": fonte})


def _precheck_email(configuracao: Configuracao) -> ResultadoCheck:
    obrig = [
        configuracao.servidor_smtp, configuracao.porta_smtp, configuracao.usuario_email,
        configuracao.senha_app_email, configuracao.email_remetente, configuracao.email_destinatario,
    ]
    if not all(obrig):
        return ResultadoCheck("Email SMTP", False, "Configuração incompleta de email.")
    try:
        with smtplib.SMTP_SSL(configuracao.servidor_smtp, configuracao.porta_smtp, timeout=configuracao.precheck_timeout) as smtp:
            smtp.login(configuracao.usuario_email, configuracao.senha_app_email)
        return ResultadoCheck("Email SMTP", True, "Login SMTP OK.")
    except Exception as erro:
        return ResultadoCheck("Email SMTP", False, f"Falha SMTP: {mascarar_segredos(str(erro))}")
