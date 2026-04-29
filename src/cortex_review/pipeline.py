from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from .configuracao import Configuracao, carregar_configuracao, carregar_temas
from .core.banco import (
    aplicar_cache_em_item, buscar_itens_nao_exibidos, conectar,
    exportar_todas_linhas, finalizar_execucao, iniciar_execucao, inserir_ou_atualizar_item,
    item_ja_analisado, marcar_como_exibido, obter_data_ultima_execucao,
)
from .core.biblioteca_kindle import BibliotecaKindle
from .core.deduplicacao import deduplicar_pares_finalistas, preencher_hash
from .core.filtro_local import pontuar_item
from .email import enviar_relatorio
from .fontes.arxiv import ClienteArxiv
from .fontes.crossref import ClienteCrossref
from .fontes.doaj import ClienteDoaj
from .fontes.google_books import ClienteGoogleBooks
from .fontes.open_library import ClienteOpenLibrary
from .fontes.openalex import ClienteOpenAlex
from .fontes.semantic_scholar import ClienteSemanticScholar
from .fontes.resiliencia import SupervisorFontes
from .util.seguranca import mascarar_segredos
from .llm.batch_api import ClienteBatchClaude, montar_requisicao_lote
from .llm.cliente_claude import ClienteClaude, ClaudeIndisponivel
from .llm.curadoria import (
    aplicar_resultado_decisao, aplicar_resultado_triagem, aplicar_resumo_completo,
    curadoria_sem_llm, montar_carga_item, montar_carga_lote,
)
from .painel import gerar_painel
from .precheck import executar_precheck
from .saida.exportacao_csv import exportar_base_csv
from .saida.exportacao_txt import montar_relatorio, salvar_relatorio


FONTES_POR_CATEGORIA = {
    "livros": {"Google Books", "Open Library"},
    "artigos": {"OpenAlex", "Crossref", "arXiv", "Semantic Scholar", "DOAJ"},
}


@dataclass
class EstadoExecucao:
    coletados: list = field(default_factory=list)
    mantidos: list = field(default_factory=list)
    inseridos: int = 0
    reaproveitados_cache: int = 0
    chamadas_claude: int = 0
    chamadas_evitadas_cache: int = 0
    chamadas_puladas_categoria: int = 0
    pendencias_resolvidas: int = 0
    pendencias_reprocessadas: int = 0
    motivo_claude_nao_executado: str | None = None
    status_claude_execucao: str = "nao_avaliado"
    claude_desativado_motivo: str | None = None
    teto_sonnet_atingido: bool = False


def configurar_logs(pasta_logs: Path) -> None:
    pasta_logs.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(pasta_logs / "cortex_review.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def montar_fontes(configuracao: Configuracao, perfil: str, fontes_aprovadas: set[str] | None = None):
    fontes = []

    def aprovada(nome: str) -> bool:
        return fontes_aprovadas is None or nome in fontes_aprovadas

    if configuracao.ativar_google_books and aprovada("Google Books"):
        fontes.append(ClienteGoogleBooks(configuracao.chave_api_google_books, configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte))
    if configuracao.ativar_open_library and aprovada("Open Library"):
        fontes.append(ClienteOpenLibrary(configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte))
    if configuracao.ativar_openalex and aprovada("OpenAlex"):
        fontes.append(ClienteOpenAlex(configuracao.email_openalex, configuracao.chave_api_openalex, configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte))
    if configuracao.ativar_crossref and aprovada("Crossref"):
        fontes.append(ClienteCrossref(configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte, email=configuracao.email_openalex))
    if perfil != "rapido" and configuracao.ativar_semantic_scholar and aprovada("Semantic Scholar"):
        fontes.append(ClienteSemanticScholar(configuracao.chave_api_semantic_scholar, configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte))
    if configuracao.ativar_arxiv and aprovada("arXiv"):
        fontes.append(ClienteArxiv(configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte))
    if perfil != "rapido" and configuracao.ativar_doaj and aprovada("DOAJ"):
        fontes.append(ClienteDoaj(configuracao.timeout_requisicao, configuracao.max_resultados_por_fonte))
    return fontes


def fonte_suporta_categoria(fonte_nome: str, categoria: str) -> bool:
    return fonte_nome in FONTES_POR_CATEGORIA.get(categoria, set())


def definir_janela_datas(modo: str, conexao):
    data_fim = date.today().isoformat()
    if modo == "primeira-varredura":
        return (date.today() - timedelta(days=730)).isoformat(), data_fim
    ultima = obter_data_ultima_execucao(conexao)
    return (ultima or (date.today() - timedelta(days=7)).isoformat()), data_fim


def contexto_biblioteca(resultado):
    return {
        "ja_existe": resultado.existe,
        "nivel_redundancia": resultado.nivel_redundancia,
        "titulo_semelhante": resultado.titulo_semelhante,
        "motivo": resultado.motivo,
    }


def contar_chamadas_planejadas(temas: dict, fontes: list) -> int:
    total = 0
    for tema in temas["temas"]:
        categorias = tema.get("categorias", ["livros", "artigos"])
        for idioma in ["en", "pt"]:
            chave = "consultas_en" if idioma == "en" else "consultas_pt"
            for _consulta in tema.get(chave, []) or []:
                for categoria in categorias:
                    total += sum(1 for fonte in fontes if fonte_suporta_categoria(fonte.nome, categoria))
    return total


def aplicar_limite_configuravel(lista, limite: int):
    if limite and limite > 0:
        return lista[:limite]
    return lista


def persistir_item(conexao, item, motivo: str, versao_prompt: str) -> int:
    """Persiste um item no banco preservando seu status de curadoria.

    Substitui ``registrar_item_monitorado``: o nome novo descreve o que a função
    realmente faz — gravar o item — sem sugerir um status específico.
    """
    item.status_curadoria_llm = item.status_curadoria_llm or "monitorado"
    if item.pontuacao_relevancia is None:
        item.pontuacao_relevancia = item.pontuacao_local
    if not item.motivo_relevancia:
        item.motivo_relevancia = item.motivo_local
    if not item.justificativa_descarte and item.descartar:
        item.justificativa_descarte = motivo
    item.versao_prompt = versao_prompt
    bruto_json = json.dumps(item.bruto, ensure_ascii=False, default=str)
    foi_inserido, _ = inserir_ou_atualizar_item(conexao, item, bruto_json)
    return 1 if foi_inserido else 0


# Compatibilidade temporária com chamadas antigas — não usar em código novo.
registrar_item_monitorado = persistir_item


def _processar_resultados_busca(
    conexao,
    biblioteca: BibliotecaKindle,
    configuracao: Configuracao,
    estado: EstadoExecucao,
    resultados,
    candidatos: list,
):
    """Decora cada item bruto vindo da fonte: filtro local, Kindle, cache."""
    for item in resultados:
        preencher_hash(item)
        estado.coletados.append(item)
        resultado_bib = biblioteca.comparar(item.titulo, item.autores)
        item.existe_na_biblioteca = resultado_bib.existe
        item.nivel_redundancia = resultado_bib.nivel_redundancia
        item.titulo_kindle_referencia = resultado_bib.titulo_semelhante
        item.motivo_biblioteca = resultado_bib.motivo
        autor_frequente = biblioteca.autor_e_frequente(item.autores)
        item = pontuar_item(
            item,
            configuracao.ativar_hard_scifi,
            configuracao.pontuacao_local_minima,
            autor_frequente=autor_frequente,
        )

        if item.existe_na_biblioteca:
            item.pontuacao_local = max(0, item.pontuacao_local - 25)
            item.motivo_local = (item.motivo_local or "") + "; penalidade biblioteca existente"
            item.descartar = True
            item.justificativa_descarte = f"Já existe ou parece existir na biblioteca Kindle: {item.titulo_kindle_referencia}"
            item.status_curadoria_llm = "descartado_kindle"
            estado.inseridos += persistir_item(conexao, item, item.justificativa_descarte, configuracao.versao_prompt)
            continue

        if item.descartado_localmente:
            item.descartar = True
            item.justificativa_descarte = "Pontuação local abaixo do mínimo."
            item.status_curadoria_llm = "descartado_filtro_local"
            if item.pontuacao_local >= max(40, configuracao.pontuacao_local_minima - 15):
                estado.inseridos += persistir_item(conexao, item, item.justificativa_descarte, configuracao.versao_prompt)
            continue

        cache = item_ja_analisado(
            conexao,
            item.hash_deduplicacao,
            configuracao.versao_prompt,
            cache_descartados_dias=configuracao.cache_descartados_dias,
        )
        if cache:
            item = aplicar_cache_em_item(item, cache)
            bruto_json = json.dumps(item.bruto, ensure_ascii=False, default=str)
            foi_inserido, _ = inserir_ou_atualizar_item(conexao, item, bruto_json)
            if foi_inserido:
                estado.inseridos += 1
            estado.reaproveitados_cache += 1
            estado.chamadas_evitadas_cache += 1
            continue

        candidatos.append((item, resultado_bib))


def _avaliar_status_inicial_claude(configuracao: Configuracao, sem_llm: bool, resultado_precheck) -> tuple[ClienteClaude | None, bool, EstadoExecucao]:
    """Decide se o Claude está habilitado nesta execução e devolve o estado inicial."""
    estado = EstadoExecucao()

    if sem_llm:
        estado.motivo_claude_nao_executado = "Execução iniciada com --sem-llm."
        estado.status_claude_execucao = "desativado_por_parametro"
        logging.warning("Rodando sem Claude API por parâmetro --sem-llm. Curadoria local será usada.")
        return None, False, estado

    if not configuracao.chave_api_anthropic:
        estado.motivo_claude_nao_executado = "CHAVE_API_ANTHROPIC ausente no .env."
        estado.status_claude_execucao = "sem_chave"
        logging.warning("Rodando sem Claude API. CHAVE_API_ANTHROPIC ausente no .env. Curadoria local será usada.")
        return None, False, estado

    if resultado_precheck is not None and not resultado_precheck.claude_ok:
        estado.motivo_claude_nao_executado = resultado_precheck.claude_motivo or "Pré-check do Claude falhou."
        estado.status_claude_execucao = "precheck_falhou"
        logging.warning("[PRECHECK] Claude indisponível. Curadoria local será usada. Motivo: %s", estado.motivo_claude_nao_executado)
        return None, False, estado

    cliente = ClienteClaude(
        configuracao.chave_api_anthropic,
        timeout=configuracao.timeout_requisicao * 3,
        usar_prompt_cache=configuracao.usar_prompt_cache,
        usar_token_counting=configuracao.usar_token_counting,
    )
    estado.status_claude_execucao = "habilitado"
    return cliente, True, estado


def _checar_teto_sonnet(configuracao: Configuracao, estado: EstadoExecucao) -> bool:
    """Retorna True se atingiu o teto duro de chamadas Sonnet."""
    if configuracao.max_chamadas_sonnet_duro <= 0:
        return False
    if estado.chamadas_claude >= configuracao.max_chamadas_sonnet_duro:
        if not estado.teto_sonnet_atingido:
            logging.warning(
                "[CUSTO] Teto duro de chamadas Sonnet atingido (%s). Itens restantes seguirão para fallback local.",
                configuracao.max_chamadas_sonnet_duro,
            )
        estado.teto_sonnet_atingido = True
        return True
    return False


_CAMINHO_PENDENTES_PV = "dados/falhas_fontes/primeira_varredura_pendente.json"


def _caminho_pendentes_pv(configuracao: Configuracao) -> Path:
    return configuracao.raiz_projeto / _CAMINHO_PENDENTES_PV


def _carregar_pendentes_pv(configuracao: Configuracao) -> list[dict]:
    caminho = _caminho_pendentes_pv(configuracao)
    if not caminho.exists():
        return []
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados.get("fontes_pendentes", [])
    except Exception:
        return []


def _salvar_pendentes_pv(configuracao: Configuracao, pendentes: list[dict]) -> None:
    caminho = _caminho_pendentes_pv(configuracao)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps({"fontes_pendentes": pendentes}, ensure_ascii=False, indent=2), encoding="utf-8")


def _registrar_fontes_ausentes_pv(
    configuracao: Configuracao, perfil: str, fontes_aprovadas: set[str], data_inicio: str, data_fim: str
) -> None:
    """Registra fontes configuradas que falharam no precheck durante primeira-varredura."""
    todas_configuradas = {f.nome for f in montar_fontes(configuracao, perfil, fontes_aprovadas=None)}
    ausentes = todas_configuradas - fontes_aprovadas
    if not ausentes:
        return
    pendentes_existentes = _carregar_pendentes_pv(configuracao)
    nomes_ja_pendentes = {p["fonte"] for p in pendentes_existentes}
    agora = datetime.now().isoformat(timespec="seconds")
    novas = [
        {"fonte": nome, "data_inicio": data_inicio, "data_fim": data_fim, "registrado_em": agora}
        for nome in sorted(ausentes)
        if nome not in nomes_ja_pendentes
    ]
    if novas:
        _salvar_pendentes_pv(configuracao, pendentes_existentes + novas)
        for p in novas:
            logging.warning(
                "[PRIMEIRA-VARREDURA] Fonte '%s' indisponível. Será recuperada na próxima execução com o período original (%s a %s).",
                p["fonte"], data_inicio, data_fim,
            )
        logging.warning(
            "[PRIMEIRA-VARREDURA] ATENÇÃO: varredura INCOMPLETA. Fontes ausentes: %s.",
            ", ".join(p["fonte"] for p in novas),
        )


def executar_pipeline(
    modo: str,
    perfil: str = "normal",
    sem_llm: bool = False,
    sem_email: bool = False,
    teste_sem_gravar: bool = False,
    sem_painel: bool = False,
):
    configuracao = carregar_configuracao()
    configurar_logs(configuracao.pasta_logs)
    temas = carregar_temas(configuracao)

    resultado_precheck = None
    fontes_aprovadas = None

    if configuracao.rodar_precheck_antes_da_coleta:
        logging.info("[PRECHECK] Iniciando verificações antes da coleta.")
        resultado_precheck = executar_precheck(
            configuracao,
            testar_claude=not sem_llm,
            testar_fontes=True,
            testar_email=configuracao.precheck_testar_email,
        )
        for check in resultado_precheck.checks:
            nivel = logging.INFO if check.ok else logging.WARNING
            logging.log(nivel, "[PRECHECK] %s | %s | %s", "OK" if check.ok else "FALHA", check.nome, check.mensagem)
        if configuracao.precheck_desativar_fonte_com_falha:
            fontes_aprovadas = resultado_precheck.fontes_aprovadas
            logging.info(
                "[PRECHECK] Fontes aprovadas para esta execução: %s",
                ", ".join(sorted(fontes_aprovadas)) if fontes_aprovadas else "nenhuma",
            )

    if modo == "primeira-varredura" and configuracao.rodar_precheck_antes_da_coleta and fontes_aprovadas is not None:
        _registrar_fontes_ausentes_pv(configuracao, perfil, fontes_aprovadas, (date.today() - timedelta(days=730)).isoformat(), date.today().isoformat())

    conexao = conectar(configuracao.caminho_banco)
    data_inicio, data_fim = definir_janela_datas(modo, conexao)
    id_execucao = iniciar_execucao(conexao, modo, perfil, data_inicio, data_fim)

    logging.info("Iniciando Cortex Review v1.0 | modo=%s | perfil=%s | periodo=%s a %s", modo, perfil, data_inicio, data_fim)

    biblioteca = BibliotecaKindle(configuracao.caminho_biblioteca_kindle)
    if biblioteca.autores_frequentes:
        logging.info("[KINDLE] Autores frequentes detectados: %s", len(biblioteca.autores_frequentes))

    fontes = montar_fontes(configuracao, perfil, fontes_aprovadas=fontes_aprovadas)
    logging.info("Fontes ativas: %s", ", ".join(f.nome for f in fontes))
    logging.info("Chamadas planejadas após filtro por categoria: %s", contar_chamadas_planejadas(temas, fontes))

    cliente_claude, claude_disponivel, estado = _avaliar_status_inicial_claude(configuracao, sem_llm, resultado_precheck)

    prompt_triagem = configuracao.prompt_triagem_lote.read_text(encoding="utf-8")
    prompt_decisao = configuracao.prompt_decisao_sonnet.read_text(encoding="utf-8")
    prompt_resumo = configuracao.prompt_resumo_top10.read_text(encoding="utf-8")

    supervisor_fontes = SupervisorFontes(
        configuracao.raiz_projeto,
        limite_erros_consecutivos=configuracao.fonte_limite_erros_consecutivos,
        cooldown_segundos=configuracao.fonte_cooldown_segundos,
        max_tentativas_pendencia=configuracao.fonte_max_tentativas_pendencia,
    )
    fontes_por_nome = {fonte.nome: fonte for fonte in fontes}

    try:
        # ----- Reprocessamento de pendências -----
        if configuracao.fonte_reprocessar_pendencias:
            pendencias = supervisor_fontes.pendencias_elegiveis()
            if pendencias:
                logging.info("[PENDENCIAS] Reprocessando %s tentativa(s) pendente(s) antes da coleta normal.", len(pendencias))

            for pendencia in pendencias:
                fonte = fontes_por_nome.get(pendencia.get("fonte"))
                if not fonte:
                    continue

                categoria = pendencia.get("categoria")
                idioma = pendencia.get("idioma")
                consulta = pendencia.get("consulta")
                tema = pendencia.get("tema") or {}

                if not categoria or not idioma or not consulta or not tema:
                    continue
                if not fonte_suporta_categoria(fonte.nome, categoria):
                    continue
                if not supervisor_fontes.fonte_disponivel(fonte.nome):
                    continue

                estado.pendencias_reprocessadas += 1
                try:
                    logging.info(
                        "[PENDENCIAS] Tentando novamente fonte=%s idioma=%s categoria=%s consulta=%s",
                        fonte.nome, idioma, categoria, consulta,
                    )
                    resultados = list(fonte.buscar(consulta, idioma, categoria, data_inicio, data_fim, tema))
                    supervisor_fontes.registrar_sucesso(fonte.nome, chave=pendencia.get("chave"))
                    estado.pendencias_resolvidas += 1
                    _processar_resultados_busca(conexao, biblioteca, configuracao, estado, resultados, estado.mantidos)
                except Exception as erro:
                    acao = supervisor_fontes.registrar_erro(
                        fonte.nome, consulta, idioma, categoria, data_inicio, data_fim, tema, erro,
                    )
                    logging.warning(
                        "[PENDENCIAS] Falha novamente fonte=%s consulta=%s erro=%s acao=%s",
                        fonte.nome, consulta, mascarar_segredos(str(erro)), acao.mensagem,
                    )

        # ----- Recuperação de fontes pendentes de primeira-varredura -----
        pendentes_pv = _carregar_pendentes_pv(configuracao)
        if pendentes_pv:
            logging.info("[PENDENTES-PV] %s fonte(s) pendente(s) de primeira-varredura para recuperar.", len(pendentes_pv))
            concluidos_pv: list[str] = []
            for pendencia_pv in pendentes_pv:
                nome_pv = pendencia_pv["fonte"]
                di_pv = pendencia_pv["data_inicio"]
                df_pv = pendencia_pv["data_fim"]
                fonte_pv = fontes_por_nome.get(nome_pv)
                if not fonte_pv:
                    logging.warning("[PENDENTES-PV] Fonte '%s' não está ativa nesta execução. Mantendo pendente.", nome_pv)
                    continue
                if fontes_aprovadas is not None and nome_pv not in fontes_aprovadas:
                    logging.warning("[PENDENTES-PV] Fonte '%s' ainda falhou no precheck. Mantendo pendente.", nome_pv)
                    continue
                logging.info("[PENDENTES-PV] Recuperando '%s' com período original %s a %s.", nome_pv, di_pv, df_pv)
                falhou_pv = False
                for tema_pv in temas["temas"]:
                    if falhou_pv:
                        break
                    categorias_pv = tema_pv.get("categorias", ["livros", "artigos"])
                    for idioma_pv in ["en", "pt"]:
                        if falhou_pv:
                            break
                        chave_pv = "consultas_en" if idioma_pv == "en" else "consultas_pt"
                        for consulta_pv in tema_pv.get(chave_pv, []) or []:
                            if falhou_pv:
                                break
                            for categoria_pv in categorias_pv:
                                if not fonte_suporta_categoria(nome_pv, categoria_pv):
                                    continue
                                if not supervisor_fontes.fonte_disponivel(nome_pv):
                                    falhou_pv = True
                                    logging.warning("[PENDENTES-PV] Fonte '%s' entrou em cooldown durante recuperação.", nome_pv)
                                    break
                                try:
                                    resultados_pv = list(fonte_pv.buscar(consulta_pv, idioma_pv, categoria_pv, di_pv, df_pv, tema_pv))
                                    supervisor_fontes.registrar_sucesso(nome_pv)
                                    _processar_resultados_busca(conexao, biblioteca, configuracao, estado, resultados_pv, estado.mantidos)
                                except Exception as erro_pv:
                                    acao_pv = supervisor_fontes.registrar_erro(nome_pv, consulta_pv, idioma_pv, categoria_pv, di_pv, df_pv, tema_pv, erro_pv)
                                    logging.warning("[PENDENTES-PV] Falha fonte=%s consulta=%s erro=%s acao=%s", nome_pv, consulta_pv, mascarar_segredos(str(erro_pv)), acao_pv.mensagem)
                                    if not supervisor_fontes.fonte_disponivel(nome_pv):
                                        falhou_pv = True
                                        break
                if not falhou_pv:
                    concluidos_pv.append(nome_pv)
                    logging.info("[PENDENTES-PV] Fonte '%s' recuperada com sucesso.", nome_pv)
            pendentes_restantes = [p for p in pendentes_pv if p["fonte"] not in concluidos_pv]
            _salvar_pendentes_pv(configuracao, pendentes_restantes)
            if not pendentes_restantes:
                logging.info("[PENDENTES-PV] Primeira varredura agora completa. Todas as fontes recuperadas.")

        # ----- Coleta principal -----
        contador = 0
        for indice_tema, tema in enumerate(temas["temas"], start=1):
            categorias = tema.get("categorias", ["livros", "artigos"])
            logging.info("[TEMA %s/%s] %s", indice_tema, len(temas["temas"]), tema.get("rotulo_pt"))

            for idioma in ["en", "pt"]:
                chave = "consultas_en" if idioma == "en" else "consultas_pt"
                for consulta in tema.get(chave, []) or []:
                    for categoria in categorias:
                        for fonte in fontes:
                            if not fonte_suporta_categoria(fonte.nome, categoria):
                                estado.chamadas_puladas_categoria += 1
                                continue
                            contador += 1
                            if configuracao.log_progresso:
                                logging.info(
                                    "[%s] fonte=%s | idioma=%s | categoria=%s | consulta=%s",
                                    contador, fonte.nome, idioma, categoria, consulta,
                                )
                            chave_tentativa = supervisor_fontes.chave_tentativa(
                                fonte.nome, consulta, idioma, categoria, data_inicio, data_fim
                            )

                            if not supervisor_fontes.fonte_disponivel(fonte.nome):
                                motivo = supervisor_fontes.motivo_indisponibilidade(fonte.nome)
                                logging.warning(
                                    "Fonte pulada por proteção automática fonte=%s consulta=%s motivo=%s",
                                    fonte.nome, consulta, motivo,
                                )
                                supervisor_fontes.registrar_pulada(fonte.nome, consulta, idioma, categoria, motivo)
                                continue

                            try:
                                resultados = list(fonte.buscar(consulta, idioma, categoria, data_inicio, data_fim, tema))
                                supervisor_fontes.registrar_sucesso(fonte.nome, chave=chave_tentativa)
                            except Exception as erro:
                                acao = supervisor_fontes.registrar_erro(
                                    fonte.nome, consulta, idioma, categoria, data_inicio, data_fim, tema, erro,
                                )
                                logging.warning(
                                    "Falha fonte=%s consulta=%s erro=%s acao=%s desativada_ate=%s",
                                    fonte.nome, consulta, mascarar_segredos(str(erro)), acao.mensagem, acao.desativada_ate,
                                )
                                continue

                            _processar_resultados_busca(conexao, biblioteca, configuracao, estado, resultados, estado.mantidos)

        logging.info(
            "Coleta concluída. coletados=%s | mantidos_sem_cache=%s | cache_reaproveitado=%s | chamadas_puladas_categoria=%s",
            len(estado.coletados), len(estado.mantidos), estado.reaproveitados_cache, estado.chamadas_puladas_categoria,
        )

        estado.mantidos = deduplicar_pares_finalistas(estado.mantidos)
        estado.mantidos.sort(key=lambda par: par[0].pontuacao_local, reverse=True)
        estado.mantidos = aplicar_limite_configuravel(estado.mantidos, configuracao.max_finalistas_por_execucao)
        logging.info("Finalistas após deduplicação: %s", len(estado.mantidos))

        # ----- Triagem Haiku em lote -----
        candidatos_sonnet = []
        if (
            cliente_claude
            and claude_disponivel
            and configuracao.usar_triagem_em_lote
            and len(estado.mantidos) > configuracao.limite_triagem_claude
        ):
            lotes = [
                estado.mantidos[indice:indice + configuracao.tamanho_lote_triagem]
                for indice in range(0, len(estado.mantidos), configuracao.tamanho_lote_triagem)
            ]
            for lote_idx, lote in enumerate(lotes, start=1):
                try:
                    logging.info("[TRIAGEM LOTE %s/%s] itens=%s", lote_idx, len(lotes), len(lote))
                    resposta = cliente_claude.chamar_json(
                        configuracao.modelo_claude_rapido,
                        prompt_triagem,
                        montar_carga_lote(lote),
                        max_tokens=configuracao.max_tokens_saida_triagem,
                    )
                    estado.chamadas_claude += 1
                    estado.status_claude_execucao = "haiku_executado"
                    resultados = {r.get("id"): r for r in resposta.get("resultados", [])}
                    for item, resultado_bib in lote:
                        r = resultados.get(item.hash_deduplicacao)
                        if not r:
                            if item.pontuacao_local >= configuracao.pontuacao_sonnet_minima:
                                candidatos_sonnet.append((item, resultado_bib))
                            else:
                                item.status_curadoria_llm = "monitorar_sem_sonnet"
                                item.descartar = item.pontuacao_local < configuracao.pontuacao_final_minima_relatorio
                                item.justificativa_descarte = "Sem resposta Haiku; não atingiu gatilho Sonnet." if item.descartar else None
                                estado.inseridos += persistir_item(conexao, item, "Sem resposta Haiku.", configuracao.versao_prompt)
                            continue
                        item = aplicar_resultado_triagem(item, r)
                        if item.passou_triagem and not item.descartar and (item.pontuacao_triagem or 0) >= configuracao.pontuacao_haiku_minima:
                            candidatos_sonnet.append((item, resultado_bib))
                        else:
                            item.status_curadoria_llm = "descartado_haiku"
                            item.descartar = True
                            item.justificativa_descarte = item.justificativa_descarte or item.motivo_triagem or "Reprovado na triagem Haiku."
                            estado.inseridos += persistir_item(conexao, item, item.justificativa_descarte, configuracao.versao_prompt)
                except ClaudeIndisponivel as erro:
                    claude_disponivel = False
                    estado.claude_desativado_motivo = str(erro)
                    estado.motivo_claude_nao_executado = estado.claude_desativado_motivo
                    estado.status_claude_execucao = "desativado_durante_triagem"
                    logging.warning("Claude indisponível na triagem. Fallback local. erro=%s", erro)
                    candidatos_sonnet.extend(lote)
                    break
                except Exception as erro:
                    logging.warning("Falha na triagem em lote: %s", erro)
                    candidatos_sonnet.extend(
                        [par for par in lote if par[0].pontuacao_local >= configuracao.pontuacao_sonnet_minima]
                    )
        else:
            candidatos_sonnet = [par for par in estado.mantidos if par[0].pontuacao_local >= configuracao.pontuacao_sonnet_minima]
            for item, _resultado_bib in estado.mantidos:
                if item.pontuacao_local < configuracao.pontuacao_sonnet_minima:
                    item.status_curadoria_llm = "monitorar_sem_sonnet"
                    item.descartar = item.pontuacao_local < configuracao.pontuacao_final_minima_relatorio
                    if item.descartar:
                        item.justificativa_descarte = "Pontuação local abaixo do gatilho Sonnet e abaixo da nota mínima do relatório."
                    estado.inseridos += persistir_item(
                        conexao,
                        item,
                        item.justificativa_descarte or "Monitorado sem Sonnet.",
                        configuracao.versao_prompt,
                    )

        candidatos_sonnet.sort(key=lambda par: (par[0].pontuacao_triagem or par[0].pontuacao_local), reverse=True)
        candidatos_sonnet = aplicar_limite_configuravel(candidatos_sonnet, configuracao.max_itens_sonnet)
        logging.info("Candidatos Sonnet: %s", len(candidatos_sonnet))

        # ----- Modo Batch API opcional -----
        if (
            configuracao.usar_batch_api
            and cliente_claude
            and claude_disponivel
            and candidatos_sonnet
        ):
            _preparar_lote_batch(configuracao, prompt_decisao, candidatos_sonnet)

        if candidatos_sonnet and (not cliente_claude or not claude_disponivel):
            if not estado.motivo_claude_nao_executado:
                estado.motivo_claude_nao_executado = "Há candidatos Sonnet, mas cliente Claude não está habilitado."
            logging.warning(
                "Nenhuma chamada Sonnet será feita. candidatos=%s motivo=%s",
                len(candidatos_sonnet), estado.motivo_claude_nao_executado,
            )

        # ----- Decisão Sonnet por item -----
        processados = []
        for idx, (item, resultado_bib) in enumerate(candidatos_sonnet, start=1):
            if not cliente_claude or not claude_disponivel:
                item = curadoria_sem_llm(item, configuracao.versao_prompt)
                processados.append((item, resultado_bib))
                continue

            if _checar_teto_sonnet(configuracao, estado):
                item = curadoria_sem_llm(item, configuracao.versao_prompt)
                processados.append((item, resultado_bib))
                continue

            carga = montar_carga_item(item, contexto_biblioteca(resultado_bib), modo_resumo="decisao")
            try:
                logging.info("[SONNET DECISAO %s/%s] %s", idx, len(candidatos_sonnet), item.titulo)
                item.tentativas_llm += 1
                resposta = cliente_claude.chamar_json(
                    configuracao.modelo_claude_final,
                    prompt_decisao,
                    carga,
                    max_tokens=configuracao.max_tokens_saida_decisao,
                )
                estado.chamadas_claude += 1
                estado.status_claude_execucao = "sonnet_executado"
                item = aplicar_resultado_decisao(item, resposta, configuracao.modelo_claude_final, configuracao.versao_prompt)
                processados.append((item, resultado_bib))
            except ClaudeIndisponivel as erro:
                claude_disponivel = False
                estado.claude_desativado_motivo = str(erro)
                estado.motivo_claude_nao_executado = estado.claude_desativado_motivo
                estado.status_claude_execucao = "desativado_durante_sonnet"
                item.erro_llm = str(erro)
                logging.warning("Claude indisponível em decisão Sonnet item=%s erro=%s", item.titulo, erro)
                item = curadoria_sem_llm(item, configuracao.versao_prompt)
                processados.append((item, resultado_bib))
            except Exception as erro:
                item.erro_llm = str(erro)
                item.status_curadoria_llm = "erro_resposta_sonnet"
                logging.warning("Falha na decisão Sonnet item=%s erro=%s", item.titulo, erro)
                item = curadoria_sem_llm(item, configuracao.versao_prompt)
                processados.append((item, resultado_bib))

        # ----- Resumo completo só para itens muito relevantes -----
        processados.sort(key=lambda par: par[0].pontuacao_relevancia or par[0].pontuacao_local, reverse=True)
        candidatos_resumo = [
            par for par in processados
            if not par[0].descartar
            and (par[0].pontuacao_relevancia or par[0].pontuacao_local) >= configuracao.pontuacao_minima_resumo_completo
        ]
        top_resumo = candidatos_resumo[:configuracao.max_resumos_completos]
        logging.info(
            "Resumo completo: %s candidatos acima de %s, top=%s",
            len(candidatos_resumo), configuracao.pontuacao_minima_resumo_completo, len(top_resumo),
        )

        if cliente_claude and claude_disponivel:
            for idx, (item, resultado_bib) in enumerate(top_resumo, start=1):
                if _checar_teto_sonnet(configuracao, estado):
                    break
                try:
                    logging.info("[RESUMO COMPLETO TOP %s/%s] %s", idx, len(top_resumo), item.titulo)
                    resposta = cliente_claude.chamar_json(
                        configuracao.modelo_claude_final,
                        prompt_resumo,
                        montar_carga_item(item, contexto_biblioteca(resultado_bib), modo_resumo="completo"),
                        max_tokens=configuracao.max_tokens_saida_resumo_completo,
                    )
                    estado.chamadas_claude += 1
                    estado.status_claude_execucao = "sonnet_resumo_executado"
                    item = aplicar_resumo_completo(item, resposta)
                except Exception as erro:
                    logging.warning("Falha no resumo completo item=%s erro=%s", item.titulo, erro)

        for item, _resultado_bib in processados:
            bruto_json = json.dumps(item.bruto, ensure_ascii=False, default=str)
            foi_inserido, _ = inserir_ou_atualizar_item(conexao, item, bruto_json)
            if foi_inserido:
                estado.inseridos += 1

        linhas = buscar_itens_nao_exibidos(conexao, configuracao.pontuacao_final_minima_relatorio)
        relatorio = montar_relatorio(linhas, modo, perfil, data_inicio, data_fim)

        caminho_relatorio = None
        caminho_painel = None
        if not teste_sem_gravar:
            caminho_relatorio = salvar_relatorio(configuracao.pasta_relatorios, relatorio, modo)
            exportar_base_csv(exportar_todas_linhas(conexao), configuracao.raiz_projeto / "dados" / "exportacoes_csv")
            if not sem_email:
                try:
                    enviar_relatorio(configuracao, caminho_relatorio, f"Cortex Review - {modo}")
                except Exception as erro:
                    logging.warning("Falha no envio por email: %s", erro)
            marcar_como_exibido(conexao, [int(linha["id"]) for linha in linhas])

            if configuracao.gerar_painel_no_pipeline and not sem_painel:
                try:
                    caminho_painel = gerar_painel(configuracao, conexao)
                    logging.info("[PAINEL] Painel HTML atualizado em %s", caminho_painel)
                except Exception as erro:
                    logging.warning("Falha ao gerar painel HTML: %s", erro)

        obs_partes = [
            f"chamadas_claude={estado.chamadas_claude}",
            f"status_claude={estado.status_claude_execucao}",
            f"motivo_claude_nao_executado={estado.motivo_claude_nao_executado}",
            f"cache_reaproveitado={estado.reaproveitados_cache}",
            f"chamadas_evitadas_cache={estado.chamadas_evitadas_cache}",
            f"chamadas_puladas_categoria={estado.chamadas_puladas_categoria}",
            f"pendencias_reprocessadas={estado.pendencias_reprocessadas}",
            f"pendencias_resolvidas={estado.pendencias_resolvidas}",
            f"teto_sonnet_atingido={estado.teto_sonnet_atingido}",
        ]
        if estado.claude_desativado_motivo:
            obs_partes.append(f"claude_desativado={estado.claude_desativado_motivo}")
        obs = "; ".join(obs_partes)

        finalizar_execucao(
            conexao, id_execucao, len(estado.coletados), len(estado.mantidos), estado.inseridos,
            len(linhas), str(caminho_relatorio) if caminho_relatorio else None, obs,
        )

        return {
            "modo": modo,
            "perfil": perfil,
            "coletados": len(estado.coletados),
            "mantidos_deduplicados": len(estado.mantidos),
            "inseridos": estado.inseridos,
            "exibidos": len(linhas),
            "cache_reaproveitado": estado.reaproveitados_cache,
            "chamadas_claude": estado.chamadas_claude,
            "status_claude": estado.status_claude_execucao,
            "motivo_claude_nao_executado": estado.motivo_claude_nao_executado,
            "chamadas_puladas_categoria": estado.chamadas_puladas_categoria,
            "pendencias_reprocessadas": estado.pendencias_reprocessadas,
            "pendencias_resolvidas": estado.pendencias_resolvidas,
            "claude_desativado": estado.claude_desativado_motivo,
            "teto_sonnet_atingido": estado.teto_sonnet_atingido,
            "relatorio": str(caminho_relatorio) if caminho_relatorio else None,
            "painel": str(caminho_painel) if caminho_painel else None,
        }

    except Exception as erro:
        finalizar_execucao(
            conexao, id_execucao, len(estado.coletados), len(estado.mantidos), estado.inseridos,
            0, None, f"erro={erro}",
        )
        raise
    finally:
        try:
            conexao.close()
        except Exception:
            pass


def _preparar_lote_batch(configuracao: Configuracao, prompt_decisao: str, candidatos: list) -> Path | None:
    """Quando ``USAR_BATCH_API=true``, gera um arquivo JSONL com requisições prontas
    para envio manual via Batch API. O pipeline síncrono continua executando — o
    arquivo é apenas insumo para experimentos com batch.
    """
    try:
        configuracao.pasta_lotes.mkdir(parents=True, exist_ok=True)
        from .util.texto import carimbo_agora
        caminho = configuracao.pasta_lotes / f"sonnet_decisao_{carimbo_agora()}.jsonl"
        with caminho.open("w", encoding="utf-8") as arquivo:
            for item, resultado_bib in candidatos:
                requisicao = montar_requisicao_lote(
                    custom_id=item.hash_deduplicacao,
                    modelo=configuracao.modelo_claude_final,
                    prompt_sistema=prompt_decisao,
                    carga_usuario=montar_carga_item(item, contexto_biblioteca(resultado_bib), modo_resumo="decisao"),
                    max_tokens=configuracao.max_tokens_saida_decisao,
                )
                arquivo.write(json.dumps(requisicao, ensure_ascii=False) + "\n")
        logging.info("[BATCH] Lote preparado para envio manual em %s (USAR_BATCH_API=true)", caminho)
        return caminho
    except Exception as erro:
        logging.warning("[BATCH] Falha ao preparar lote: %s", erro)
        return None


_BANNER = """
  ╔══════════════════════════════════════════════════════════╗
  ║                    CORTEX REVIEW v1.0                    ║
  ║         Curadoria inteligente de livros e artigos        ║
  ╠══════════════════════════════════════════════════════════╣
  ║  Lucas S. Tavares  |  X: @lstavares84                    ║
  ║  github.com/lstavares84  |  linkedin.com/in/tavareslucas ║
  ║  buymeacoffee.com/lstavares84                            ║
  ╚══════════════════════════════════════════════════════════╝
"""

_RODAPE = "  X: @lstavares84  |  github.com/lstavares84  |  linkedin.com/in/tavareslucas  |  buymeacoffee.com/lstavares84"


def main():
    parser = argparse.ArgumentParser(description="Cortex Review v1.0")
    parser.add_argument("--modo", choices=["primeira-varredura", "semanal"], default="semanal")
    parser.add_argument("--perfil", choices=["normal", "rapido"], default="rapido")
    parser.add_argument("--sem-llm", action="store_true")
    parser.add_argument("--sem-email", action="store_true")
    parser.add_argument("--sem-painel", action="store_true")
    parser.add_argument("--teste-sem-gravar", action="store_true")
    args = parser.parse_args()

    print(_BANNER)

    resultado = executar_pipeline(
        args.modo,
        args.perfil,
        args.sem_llm,
        args.sem_email,
        args.teste_sem_gravar,
        args.sem_painel,
    )

    print("\n  Resultado:")
    campos_principais = [
        ("modo", "Modo"),
        ("coletados", "Itens coletados"),
        ("mantidos_deduplicados", "Finalistas deduplicados"),
        ("inseridos", "Inseridos no banco"),
        ("exibidos", "Novos no relatório"),
        ("cache_reaproveitado", "Cache reaproveitado"),
        ("chamadas_claude", "Chamadas Claude"),
        ("status_claude", "Status Claude"),
        ("pendencias_resolvidas", "Pendências resolvidas"),
        ("relatorio", "Relatório"),
        ("painel", "Painel HTML"),
    ]
    for chave, rotulo in campos_principais:
        if chave in resultado:
            print(f"  - {rotulo}: {resultado[chave]}")
    if resultado.get("motivo_claude_nao_executado"):
        print(f"  - Motivo Claude: {resultado['motivo_claude_nao_executado']}")
    if resultado.get("claude_desativado"):
        print(f"  - Claude desativado: {resultado['claude_desativado']}")

    print(f"\n{_RODAPE}\n")


if __name__ == "__main__":
    main()
