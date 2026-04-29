from __future__ import annotations

import hashlib
import json
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from cortex_review.util.seguranca import mascarar_segredos


class ErroFonteTemporario(Exception):
    """Erro temporário de fonte externa após esgotar tentativas."""

    def __init__(self, fonte: str, tipo: str, mensagem: str, status_code: int | None = None) -> None:
        super().__init__(mensagem)
        self.fonte = fonte
        self.tipo = tipo
        self.status_code = status_code


@dataclass
class EstadoFonte:
    erros_consecutivos: int = 0
    total_erros: int = 0
    total_rate_limit: int = 0
    total_sucessos: int = 0
    desativada_ate: datetime | None = None
    ultimo_erro: str | None = None
    ultima_acao: str | None = None


@dataclass
class AcaoFonte:
    tipo: str
    mensagem: str
    desativada_ate: str | None = None


def classificar_erro(erro: Exception) -> str:
    texto = str(erro).lower()

    resposta = getattr(erro, "response", None)
    if resposta is not None:
        try:
            codigo = resposta.status_code
            if codigo == 429:
                return "rate_limit"
            if 500 <= codigo <= 599:
                return "server"
            if codigo in {401, 402, 403}:
                return "auth_billing_permission"
            if 400 <= codigo <= 499:
                return "client"
        except Exception:
            pass

    if isinstance(erro, ErroFonteTemporario):
        return erro.tipo

    if "429" in texto or "too many requests" in texto or "rate limit" in texto:
        return "rate_limit"
    if "failed to resolve" in texto or "getaddrinfo failed" in texto or "nameresolutionerror" in texto:
        return "dns"
    if "timeout" in texto or "timed out" in texto:
        return "timeout"
    if "connection" in texto or "connectionreset" in texto or "connection aborted" in texto:
        return "connection"
    if "500" in texto or "502" in texto or "503" in texto or "504" in texto:
        return "server"
    return "unknown"


_PADROES_QUOTA_DIARIA = (
    "per day",
    "daily",
    "midnight",
    "queries per day",
    "quota exceeded for quota metric",
    "insufficient budget",
    "resets at midnight",
)


def _segundos_ate_meia_noite_utc() -> int:
    """Segundos até 00:05 UTC do dia seguinte (5 min de margem pós-reset)."""
    agora = datetime.now(timezone.utc)
    meia_noite = (agora + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
    return max(300, int((meia_noite - agora).total_seconds()))


def _espera_com_jitter(segundos: float) -> None:
    if segundos <= 0:
        return
    jitter = random.uniform(0, min(1.0, segundos * 0.15))
    time.sleep(segundos + jitter)


def _retry_after_segundos(resposta: requests.Response) -> float | None:
    valor = resposta.headers.get("Retry-After")
    if not valor:
        return None
    try:
        return max(1.0, float(valor))
    except ValueError:
        return None


def get_json_com_retry(
    fonte: str,
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    timeout: int = 30,
    max_tentativas: int = 4,
    backoff_inicial: float = 5.0,
    backoff_maximo: float = 90.0,
    intervalo_minimo: float = 0.0,
) -> dict:
    resposta = _get_com_retry(
        fonte=fonte,
        url=url,
        params=params,
        headers=headers,
        timeout=timeout,
        max_tentativas=max_tentativas,
        backoff_inicial=backoff_inicial,
        backoff_maximo=backoff_maximo,
        intervalo_minimo=intervalo_minimo,
    )
    try:
        return resposta.json()
    except Exception as erro:
        raise ErroFonteTemporario(fonte, "json", f"Resposta não é JSON válido: {mascarar_segredos(str(erro))}") from erro


def get_text_com_retry(
    fonte: str,
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    timeout: int = 30,
    max_tentativas: int = 4,
    backoff_inicial: float = 5.0,
    backoff_maximo: float = 90.0,
    intervalo_minimo: float = 0.0,
) -> str:
    resposta = _get_com_retry(
        fonte=fonte,
        url=url,
        params=params,
        headers=headers,
        timeout=timeout,
        max_tentativas=max_tentativas,
        backoff_inicial=backoff_inicial,
        backoff_maximo=backoff_maximo,
        intervalo_minimo=intervalo_minimo,
    )
    return resposta.text


def _get_com_retry(
    fonte: str,
    url: str,
    params: dict | None,
    headers: dict | None,
    timeout: int,
    max_tentativas: int,
    backoff_inicial: float,
    backoff_maximo: float,
    intervalo_minimo: float,
) -> requests.Response:
    ultimo_erro: Exception | None = None

    for tentativa in range(1, max_tentativas + 1):
        if tentativa > 1 and intervalo_minimo > 0:
            _espera_com_jitter(intervalo_minimo)

        try:
            resposta = requests.get(url, params=params, headers=headers or {}, timeout=timeout)

            if resposta.status_code == 429:
                corpo = (resposta.text or "").lower()
                if any(p in corpo for p in _PADROES_QUOTA_DIARIA):
                    # Quota diária esgotada: retentar na mesma execução é inútil.
                    raise ErroFonteTemporario(
                        fonte, "quota_diaria",
                        f"Quota diária esgotada em {fonte} — resetará à meia-noite UTC",
                        status_code=429,
                    )
                retry_after = _retry_after_segundos(resposta)
                espera = retry_after if retry_after is not None else min(backoff_maximo, backoff_inicial * (2 ** (tentativa - 1)))
                logging.warning(
                    "[RESILIENCIA] %s recebeu 429. tentativa=%s/%s. aguardando %.1fs antes de tentar novamente.",
                    fonte, tentativa, max_tentativas, espera,
                )
                if tentativa < max_tentativas:
                    _espera_com_jitter(espera)
                    continue
                raise ErroFonteTemporario(fonte, "rate_limit", f"HTTP 429 Too Many Requests em {fonte}", status_code=429)

            if resposta.status_code in {500, 502, 503, 504}:
                espera = min(backoff_maximo, backoff_inicial * (2 ** (tentativa - 1)))
                logging.warning(
                    "[RESILIENCIA] %s recebeu HTTP %s. tentativa=%s/%s. aguardando %.1fs.",
                    fonte, resposta.status_code, tentativa, max_tentativas, espera,
                )
                if tentativa < max_tentativas:
                    _espera_com_jitter(espera)
                    continue
                raise ErroFonteTemporario(fonte, "server", f"HTTP {resposta.status_code} em {fonte}", status_code=resposta.status_code)

            # 4xx (exceto 429 já tratado acima): erro de query, não falha da fonte.
            # Levanta imediatamente sem retry — mesmos parâmetros produziriam o mesmo erro.
            if 400 <= resposta.status_code <= 499:
                corpo = (resposta.text or "")[:300]
                raise ErroFonteTemporario(
                    fonte, "client",
                    f"HTTP {resposta.status_code} em {fonte} — query inválida: {corpo}",
                    status_code=resposta.status_code,
                )

            resposta.raise_for_status()
            return resposta

        except ErroFonteTemporario:
            raise

        except requests.RequestException as erro:
            ultimo_erro = erro
            tipo = classificar_erro(erro)
            espera = min(backoff_maximo, backoff_inicial * (2 ** (tentativa - 1)))
            logging.warning(
                "[RESILIENCIA] Falha %s em %s. tentativa=%s/%s. erro=%s",
                tipo, fonte, tentativa, max_tentativas, mascarar_segredos(str(erro)),
            )
            if tentativa < max_tentativas and tipo in {"dns", "timeout", "connection", "server", "rate_limit", "unknown"}:
                _espera_com_jitter(espera)
                continue
            raise ErroFonteTemporario(fonte, tipo, mascarar_segredos(str(erro))) from erro

    raise ErroFonteTemporario(fonte, "unknown", mascarar_segredos(str(ultimo_erro or "erro desconhecido")))


class SupervisorFontes:
    """Controla erros sequenciais, cooldowns e pendências de coleta.

    Persiste o estado de cooldown entre execuções em ``estado_fontes.json``.
    """

    LIMITE_TAMANHO_EVENTOS_BYTES = 5 * 1024 * 1024  # rotaciona acima de ~5 MiB
    LIMITE_ARQUIVOS_EVENTOS_ROTACIONADOS = 5

    def __init__(
        self,
        raiz_projeto: Path,
        limite_erros_consecutivos: int = 3,
        cooldown_segundos: int = 180,
        max_tentativas_pendencia: int = 10,
    ) -> None:
        self.raiz_projeto = raiz_projeto
        self.limite_erros_consecutivos = max(1, limite_erros_consecutivos)
        self.cooldown_segundos = max(30, cooldown_segundos)
        self.max_tentativas_pendencia = max(1, max_tentativas_pendencia)
        self.pasta = raiz_projeto / "dados" / "falhas_fontes"
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.pendencias_path = self.pasta / "pendencias.json"
        self.eventos_path = self.pasta / "eventos_fontes.jsonl"
        self.estado_path = self.pasta / "estado_fontes.json"
        self.estados: dict[str, EstadoFonte] = self._carregar_estado()

    # ------------------------------------------------------------------
    # Estado e disponibilidade
    # ------------------------------------------------------------------
    def fonte_disponivel(self, fonte: str) -> bool:
        estado = self.estados.get(fonte)
        if not estado or not estado.desativada_ate:
            return True
        if datetime.now() >= estado.desativada_ate:
            # Cooldown expirado: zera contagem para não herdar penalidade da execução anterior.
            estado.desativada_ate = None
            estado.erros_consecutivos = 0
            self._salvar_estado()
            return True
        return False

    def motivo_indisponibilidade(self, fonte: str) -> str:
        estado = self.estados.get(fonte)
        if not estado or not estado.desativada_ate:
            return ""
        return f"fonte em cooldown até {estado.desativada_ate.isoformat(timespec='seconds')} | último erro: {estado.ultimo_erro}"

    def chave_tentativa(self, fonte: str, consulta: str, idioma: str, categoria: str, data_inicio: str, data_fim: str) -> str:
        base = json.dumps(
            {
                "fonte": fonte,
                "consulta": consulta,
                "idioma": idioma,
                "categoria": categoria,
                "data_inicio": data_inicio,
                "data_fim": data_fim,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(base.encode("utf-8")).hexdigest()

    # ------------------------------------------------------------------
    # Registro de sucesso, erro e pulada
    # ------------------------------------------------------------------
    def registrar_sucesso(self, fonte: str, chave: str | None = None) -> None:
        estado = self.estados.setdefault(fonte, EstadoFonte())
        estado.erros_consecutivos = 0
        estado.total_sucessos += 1
        estado.ultima_acao = "sucesso"
        if chave:
            self.remover_pendencia(chave)
        self._salvar_estado()
        self._registrar_evento({"tipo": "sucesso", "fonte": fonte, "chave": chave})

    def registrar_pulada(self, fonte: str, consulta: str, idioma: str, categoria: str, motivo: str) -> None:
        self._registrar_evento(
            {
                "tipo": "pulada",
                "fonte": fonte,
                "consulta": consulta,
                "idioma": idioma,
                "categoria": categoria,
                "motivo": motivo,
            }
        )

    def registrar_erro(
        self,
        fonte: str,
        consulta: str,
        idioma: str,
        categoria: str,
        data_inicio: str,
        data_fim: str,
        tema: dict,
        erro: Exception,
    ) -> AcaoFonte:
        tipo = classificar_erro(erro)
        mensagem = mascarar_segredos(str(erro))
        chave = self.chave_tentativa(fonte, consulta, idioma, categoria, data_inicio, data_fim)
        estado = self.estados.setdefault(fonte, EstadoFonte())

        # Quota diária esgotada: ativa cooldown imediatamente até meia-noite UTC.
        # Não salva como pendência — a próxima execução (amanhã) tentará novamente.
        if tipo == "quota_diaria":
            estado.total_rate_limit += 1
            estado.total_erros += 1
            estado.ultimo_erro = mensagem
            cooldown = _segundos_ate_meia_noite_utc()
            estado.desativada_ate = datetime.now() + timedelta(seconds=cooldown)
            estado.ultima_acao = "cooldown_quota_diaria"
            self._salvar_estado()
            self._registrar_evento({
                "tipo": "quota_diaria",
                "fonte": fonte,
                "consulta": consulta,
                "tipo_erro": tipo,
                "erro": mensagem,
                "desativada_ate": estado.desativada_ate.isoformat(timespec="seconds"),
            })
            logging.warning(
                "[%s] Quota diária esgotada. Fonte pausada até %s (meia-noite UTC).",
                fonte, estado.desativada_ate.strftime("%H:%M"),
            )
            return AcaoFonte(
                tipo="cooldown_quota_diaria",
                mensagem="Quota diária esgotada; fonte pausada até meia-noite UTC",
                desativada_ate=estado.desativada_ate.isoformat(timespec="seconds"),
            )

        # Erros 4xx (client): falha desta query específica, não da fonte.
        # Não penaliza erros_consecutivos, não ativa cooldown, não salva como pendência
        # (a mesma query com os mesmos parâmetros falharia novamente).
        if tipo == "client":
            estado.ultimo_erro = mensagem
            estado.ultima_acao = "skip_query"
            self._salvar_estado()
            self._registrar_evento({
                "tipo": "erro_query",
                "fonte": fonte,
                "consulta": consulta,
                "idioma": idioma,
                "categoria": categoria,
                "tipo_erro": tipo,
                "erro": mensagem,
                "chave": chave,
            })
            return AcaoFonte(tipo="skip_query", mensagem=f"HTTP 4xx na query '{consulta}' — query ignorada, fonte não penalizada")

        estado.erros_consecutivos += 1
        estado.total_erros += 1
        estado.ultimo_erro = mensagem

        if tipo == "rate_limit":
            estado.total_rate_limit += 1

        cooldown = self._calcular_cooldown(tipo, estado.erros_consecutivos)
        acao_tipo = "registrar_pendencia"

        if tipo in {"rate_limit", "dns", "timeout", "connection", "server"}:
            proxima_tentativa = datetime.now() + timedelta(seconds=cooldown)
        else:
            proxima_tentativa = datetime.now() + timedelta(hours=6)

        if estado.erros_consecutivos >= self.limite_erros_consecutivos or tipo == "rate_limit":
            estado.desativada_ate = proxima_tentativa
            acao_tipo = "cooldown_fonte"
            estado.ultima_acao = acao_tipo

        tentativas_atual = self._obter_tentativas_pendencia(chave) + 1
        descartada_por_max_tentativas = False

        if tentativas_atual > self.max_tentativas_pendencia:
            descartada_por_max_tentativas = True
            self.remover_pendencia(chave)
            acao_tipo = "pendencia_descartada_max_tentativas"
        else:
            self.salvar_pendencia(
                {
                    "chave": chave,
                    "fonte": fonte,
                    "consulta": consulta,
                    "idioma": idioma,
                    "categoria": categoria,
                    "data_inicio": data_inicio,
                    "data_fim": data_fim,
                    "tema": tema,
                    "tipo_erro": tipo,
                    "erro": mensagem,
                    "tentativas": tentativas_atual,
                    "criado_em": datetime.now().isoformat(timespec="seconds"),
                    "proxima_tentativa_em": proxima_tentativa.isoformat(timespec="seconds"),
                }
            )

        self._salvar_estado()

        evento = {
            "tipo": "erro",
            "fonte": fonte,
            "consulta": consulta,
            "idioma": idioma,
            "categoria": categoria,
            "tipo_erro": tipo,
            "erro": mensagem,
            "erros_consecutivos": estado.erros_consecutivos,
            "acao": acao_tipo,
            "tentativas": tentativas_atual,
            "descartada_por_max_tentativas": descartada_por_max_tentativas,
            "desativada_ate": estado.desativada_ate.isoformat(timespec="seconds") if estado.desativada_ate else None,
            "chave": chave,
        }
        self._registrar_evento(evento)

        if estado.desativada_ate:
            return AcaoFonte(
                tipo=acao_tipo,
                mensagem=f"{tipo}; fonte pausada temporariamente; tentativa salva para reprocessamento",
                desativada_ate=estado.desativada_ate.isoformat(timespec="seconds"),
            )
        return AcaoFonte(tipo=acao_tipo, mensagem=f"{tipo}; tentativa salva para reprocessamento")

    def _calcular_cooldown(self, tipo: str, erros_consecutivos: int) -> int:
        if tipo == "quota_diaria":
            return _segundos_ate_meia_noite_utc()
        if tipo == "rate_limit":
            return min(30 * (2 ** max(0, erros_consecutivos - 1)), 900)
        if tipo in {"dns", "timeout", "connection"}:
            return min(60 * erros_consecutivos, 600)
        if tipo == "server":
            return min(45 * erros_consecutivos, 600)
        return 6 * 60 * 60

    # ------------------------------------------------------------------
    # Pendências
    # ------------------------------------------------------------------
    def pendencias_elegiveis(self) -> list[dict]:
        pendencias = self._carregar_pendencias()
        agora = datetime.now()
        elegiveis = []
        for pendencia in pendencias.values():
            proxima = pendencia.get("proxima_tentativa_em")
            try:
                dt = datetime.fromisoformat(proxima) if proxima else agora
            except Exception:
                dt = agora
            if dt <= agora:
                elegiveis.append(pendencia)
        return elegiveis

    def salvar_pendencia(self, pendencia: dict) -> None:
        pendencias = self._carregar_pendencias()
        existente = pendencias.get(pendencia["chave"], {})
        if existente and "criado_em" in existente:
            pendencia["criado_em"] = existente["criado_em"]
        pendencias[pendencia["chave"]] = pendencia
        self._salvar_pendencias(pendencias)

    def remover_pendencia(self, chave: str) -> None:
        pendencias = self._carregar_pendencias()
        if chave in pendencias:
            pendencias.pop(chave, None)
            self._salvar_pendencias(pendencias)
            self._registrar_evento({"tipo": "pendencia_resolvida", "chave": chave})

    def _obter_tentativas_pendencia(self, chave: str) -> int:
        pendencias = self._carregar_pendencias()
        try:
            return int(pendencias.get(chave, {}).get("tentativas", 0))
        except Exception:
            return 0

    def _carregar_pendencias(self) -> dict[str, dict]:
        if not self.pendencias_path.exists():
            return {}
        try:
            return json.loads(self.pendencias_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _salvar_pendencias(self, pendencias: dict[str, dict]) -> None:
        tmp = self.pendencias_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(pendencias, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.pendencias_path)

    # ------------------------------------------------------------------
    # Estado persistido
    # ------------------------------------------------------------------
    def _carregar_estado(self) -> dict[str, EstadoFonte]:
        if not self.estado_path.exists():
            return {}
        try:
            bruto = json.loads(self.estado_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
        estados: dict[str, EstadoFonte] = {}
        agora = datetime.now()
        for fonte, dados in bruto.items():
            desativada = dados.get("desativada_ate")
            try:
                dt = datetime.fromisoformat(desativada) if desativada else None
            except Exception:
                dt = None
            # Se o cooldown já expirou ao carregar o estado, começa a execução com slate limpo.
            if dt is not None and dt <= agora:
                dt = None
                erros_consecutivos = 0
            else:
                erros_consecutivos = int(dados.get("erros_consecutivos", 0))
            estados[fonte] = EstadoFonte(
                erros_consecutivos=erros_consecutivos,
                total_erros=int(dados.get("total_erros", 0)),
                total_rate_limit=int(dados.get("total_rate_limit", 0)),
                total_sucessos=int(dados.get("total_sucessos", 0)),
                desativada_ate=dt,
                ultimo_erro=dados.get("ultimo_erro"),
                ultima_acao=dados.get("ultima_acao"),
            )
        return estados

    def _salvar_estado(self) -> None:
        bruto = {
            fonte: {
                "erros_consecutivos": estado.erros_consecutivos,
                "total_erros": estado.total_erros,
                "total_rate_limit": estado.total_rate_limit,
                "total_sucessos": estado.total_sucessos,
                "desativada_ate": estado.desativada_ate.isoformat(timespec="seconds") if estado.desativada_ate else None,
                "ultimo_erro": estado.ultimo_erro,
                "ultima_acao": estado.ultima_acao,
            }
            for fonte, estado in self.estados.items()
        }
        tmp = self.estado_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(bruto, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.estado_path)

    # ------------------------------------------------------------------
    # Eventos com rotação
    # ------------------------------------------------------------------
    def _registrar_evento(self, evento: dict) -> None:
        evento = dict(evento)
        evento["timestamp"] = datetime.now().isoformat(timespec="seconds")
        self._rotacionar_eventos_se_necessario()
        with self.eventos_path.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(evento, ensure_ascii=False) + "\n")

    def _rotacionar_eventos_se_necessario(self) -> None:
        try:
            if not self.eventos_path.exists():
                return
            if self.eventos_path.stat().st_size < self.LIMITE_TAMANHO_EVENTOS_BYTES:
                return
        except OSError:
            return
        for indice in range(self.LIMITE_ARQUIVOS_EVENTOS_ROTACIONADOS, 0, -1):
            origem = self.eventos_path.with_suffix(f".jsonl.{indice}")
            destino = self.eventos_path.with_suffix(f".jsonl.{indice + 1}")
            if origem.exists():
                if indice >= self.LIMITE_ARQUIVOS_EVENTOS_ROTACIONADOS:
                    try:
                        origem.unlink()
                    except OSError:
                        pass
                else:
                    try:
                        origem.replace(destino)
                    except OSError:
                        pass
        try:
            self.eventos_path.replace(self.eventos_path.with_suffix(".jsonl.1"))
        except OSError:
            pass


# Mantém import legado: precheck.py e pipeline.py importam mascarar_segredos daqui.
__all__ = [
    "ErroFonteTemporario",
    "EstadoFonte",
    "AcaoFonte",
    "classificar_erro",
    "get_json_com_retry",
    "get_text_com_retry",
    "SupervisorFontes",
    "mascarar_segredos",
]
