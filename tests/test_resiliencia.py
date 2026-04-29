import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from cortex_review.fontes.resiliencia import (
    SupervisorFontes,
    classificar_erro,
    ErroFonteTemporario,
)


def test_classifica_429():
    erro = ErroFonteTemporario("X", "rate_limit", "HTTP 429 Too Many Requests")
    assert classificar_erro(erro) == "rate_limit"


def test_classifica_dns():
    class FakeErro(Exception):
        pass
    assert classificar_erro(FakeErro("getaddrinfo failed")) == "dns"


def test_classifica_timeout():
    class FakeErro(Exception):
        pass
    assert classificar_erro(FakeErro("Read timed out")) == "timeout"


def test_supervisor_persiste_cooldown_entre_instancias(tmp_path: Path):
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=60)
    erro = ErroFonteTemporario("X", "rate_limit", "HTTP 429")
    sup.registrar_erro("Crossref", "q", "en", "artigos", "2025-01-01", "2025-12-31", {}, erro)
    assert not sup.fonte_disponivel("Crossref")

    nova = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=60)
    assert not nova.fonte_disponivel("Crossref"), "cooldown deve sobreviver entre execuções"


def test_supervisor_descarta_pendencia_apos_max_tentativas(tmp_path: Path):
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=99, cooldown_segundos=60, max_tentativas_pendencia=2)
    erro = ErroFonteTemporario("X", "timeout", "timed out")
    for _ in range(5):
        sup.registrar_erro("OpenAlex", "qq", "en", "artigos", "2025-01-01", "2025-12-31", {"id": "t"}, erro)
    pendencias = sup._carregar_pendencias()
    assert all(int(p.get("tentativas", 0)) <= 2 for p in pendencias.values())


def test_supervisor_remove_pendencia_no_sucesso(tmp_path: Path):
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=10)
    erro = ErroFonteTemporario("X", "server", "HTTP 500")
    acao = sup.registrar_erro("DOAJ", "q", "en", "artigos", "2025-01-01", "2025-12-31", {"id": "t"}, erro)
    chave = sup.chave_tentativa("DOAJ", "q", "en", "artigos", "2025-01-01", "2025-12-31")
    assert chave in sup._carregar_pendencias()
    sup.registrar_sucesso("DOAJ", chave=chave)
    assert chave not in sup._carregar_pendencias()


def test_erro_client_nao_ativa_cooldown_nem_conta_consecutivo(tmp_path: Path):
    """Erros 4xx (client) não devem penalizar a fonte nem acionar cooldown."""
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=60)
    erro = ErroFonteTemporario("Crossref", "client", "HTTP 400 Bad Request", status_code=400)
    acao = sup.registrar_erro("Crossref", "bad query", "en", "artigos", "2025-01-01", "2025-12-31", {}, erro)

    assert acao.tipo == "skip_query"
    assert sup.fonte_disponivel("Crossref"), "400 não deve colocar a fonte em cooldown"
    estado = sup.estados["Crossref"]
    assert estado.erros_consecutivos == 0, "400 não deve incrementar erros_consecutivos"
    assert estado.desativada_ate is None


def test_erro_client_nao_salva_pendencia(tmp_path: Path):
    """Erros 4xx não devem ser salvos como pendência (retentar com os mesmos params falharia novamente)."""
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=60)
    erro = ErroFonteTemporario("Crossref", "client", "HTTP 400", status_code=400)
    sup.registrar_erro("Crossref", "bad query", "en", "artigos", "2025-01-01", "2025-12-31", {}, erro)
    assert not sup._carregar_pendencias(), "400 não deve gerar pendência"


def test_cooldown_expirado_zera_erros_consecutivos_ao_carregar(tmp_path: Path):
    """Estado carregado com cooldown já expirado deve começar com erros_consecutivos=0."""
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=60)
    # Simula estado salvo com cooldown no passado
    estado_falso = {
        "Crossref": {
            "erros_consecutivos": 3,
            "total_erros": 3,
            "total_rate_limit": 0,
            "total_sucessos": 0,
            "desativada_ate": (datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds"),
            "ultimo_erro": "HTTP 429",
            "ultima_acao": "cooldown_fonte",
        }
    }
    (tmp_path / "dados" / "falhas_fontes").mkdir(parents=True, exist_ok=True)
    (tmp_path / "dados" / "falhas_fontes" / "estado_fontes.json").write_text(
        json.dumps(estado_falso), encoding="utf-8"
    )
    nova = SupervisorFontes(tmp_path, limite_erros_consecutivos=3, cooldown_segundos=60)
    assert nova.fonte_disponivel("Crossref"), "cooldown expirado deve liberar a fonte"
    assert nova.estados["Crossref"].erros_consecutivos == 0, "erros_consecutivos deve ser zerado"


def test_fonte_disponivel_zera_erros_ao_expirar_durante_execucao(tmp_path: Path):
    """fonte_disponivel() deve zerar erros_consecutivos quando o cooldown expira em memória."""
    sup = SupervisorFontes(tmp_path, limite_erros_consecutivos=1, cooldown_segundos=60)
    # Injeta cooldown expirado diretamente em memória
    from cortex_review.fontes.resiliencia import EstadoFonte
    sup.estados["X"] = EstadoFonte(
        erros_consecutivos=5,
        desativada_ate=datetime.now() - timedelta(seconds=1),
    )
    assert sup.fonte_disponivel("X")
    assert sup.estados["X"].erros_consecutivos == 0
    assert sup.estados["X"].desativada_ate is None


def test_supervisor_rotaciona_eventos_acima_do_limite(tmp_path: Path):
    sup = SupervisorFontes(tmp_path)
    sup.LIMITE_TAMANHO_EVENTOS_BYTES = 50  # forçar rotação
    for indice in range(50):
        sup._registrar_evento({"tipo": "teste", "indice": indice, "blob": "x" * 10})
    rotacionados = list(tmp_path.glob("dados/falhas_fontes/eventos_fontes.jsonl.*"))
    if not rotacionados:
        rotacionados = list((tmp_path / "dados" / "falhas_fontes").glob("eventos_fontes.jsonl.*"))
    assert rotacionados, "deveria ter pelo menos um arquivo rotacionado"
