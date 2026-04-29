from __future__ import annotations

from .modelos import ItemConhecimento
from cortex_review.util.texto import normalizar_texto


# ─────────────────────────────────────────────────────────────────────────────
# Classificação de temas por domínio
# ─────────────────────────────────────────────────────────────────────────────

TEMAS_INDUSTRIAIS = frozenset({
    "projetos_industriais_capex",
    "contratos_claims_governanca",
    "portfolio_pmo_estrategia",
    "ia_dados_bim_automacao",   # ID legado — mantido para compatibilidade com registros antigos
})

TEMAS_FINANCAS = frozenset({
    "financas_acoes_mercado",
    "financas_comportamentais_mercado",   # ID legado
})


# ─────────────────────────────────────────────────────────────────────────────
# Termos núcleo — industriais e transversais
# ─────────────────────────────────────────────────────────────────────────────

# Aplicados APENAS a temas industriais
TERMOS_NUCLEO_INDUSTRIAL = {
    "industrial": 8, "capital project": 12, "capex": 14, "megaproject": 12,
    "commissioning": 10, "startup": 7, "constructability": 9, "construction": 6,
    "project controls": 12, "change order": 12,
    "projetos industriais": 12, "projetos de capital": 12,
    "comissionamento": 10,
}

# Aplicados a todos os temas (exceto hard_scifi, que tem régua própria)
TERMOS_NUCLEO_TRANSVERSAL = {
    "portfolio": 9, "pmo": 9, "governance": 8,
    "contract": 10, "contracts": 10, "dispute": 10, "risk": 7,
    "bim": 8, "digital twin": 8,
    "analytics": 8, "data-driven": 8, "machine learning": 7, "predictive": 7,
    "leadership": 5, "decision": 7, "uncertainty": 7, "systems": 5,
    "gestão de projetos": 8,
    "contratos": 12, "pleitos": 14, "anti pleitos": 14,
    "governança": 9, "portfólio": 8, "riscos": 7, "liderança": 5,
    "inteligência artificial": 8, "dados": 5, "gêmeo digital": 8,
}

TERMOS_CONTRATOS_FORTES = {
    "epc": 28, "fidic": 24, "delay analysis": 24, "construction disputes": 22,
    "construction dispute": 22, "contract administration": 22, "risk allocation": 20,
    "claims management": 20, "time bar": 18, "engineer s determination": 18,
    "differing site conditions": 18, "dispute resolution": 16,
    "performance guarantees": 16, "change orders": 16,
    "contratos epc": 28, "administração contratual": 22,
    "alocação de risco": 20, "pleitos contratuais": 22,
}


# ─────────────────────────────────────────────────────────────────────────────
# Termos financeiros — ações, valuation, fusion analysis
# ─────────────────────────────────────────────────────────────────────────────

TERMOS_FINANCAS_ACOES = {
    "stock analysis": 14, "equity research": 14, "fundamental analysis": 12,
    "stock valuation": 12, "dividend investing": 10, "stock market": 10,
    "equity investing": 10, "value investing": 12, "growth investing": 10,
    "behavioral finance": 12, "fusion analysis": 16, "intrinsic value": 10,
    "margin of safety": 10, "investment thesis": 10, "discounted cash flow": 12,
    "financial modeling": 10, "portfolio allocation": 10, "market analysis": 8,
    "análise de ações": 14, "análise fundamentalista": 14, "valuation": 12,
    "análise de ativos": 10, "dividendos": 10, "mercado de ações": 12,
    "investimento em ações": 12, "preço justo": 10, "análise fusion": 16,
    "finanças comportamentais": 12, "tomada de decisão em investimentos": 10,
    "alocação de portfólio": 10, "gestão de risco em investimentos": 10,
}


# ─────────────────────────────────────────────────────────────────────────────
# Termos hard sci-fi
# ─────────────────────────────────────────────────────────────────────────────

TERMOS_HARD_SCIFI = {
    "hard science fiction": 20, "hard sci-fi": 20, "hard scifi": 20,
    "realistic science fiction": 16, "near future": 12, "space engineering": 14,
    "orbital mechanics": 12, "astrophysics": 10, "terraforming": 12,
    "cybernetics": 10, "biotechnology": 10, "first contact": 10,
    "generation ship": 12, "dyson sphere": 10, "fermi paradox": 10,
    "science fiction": 6,
    "ficção científica hard": 20, "ficção científica realista": 16,
    "ficção científica tecnológica": 14, "futuro próximo": 10,
}

TERMOS_SCIFI_GENERICO = {
    "space opera", "dystopian romance", "romantic science fiction", "fantasy science fiction",
    "young adult", "alien romance", "distopia romântica", "fantasia científica", "ficção juvenil",
}


# ─────────────────────────────────────────────────────────────────────────────
# Filtros de contexto
# ─────────────────────────────────────────────────────────────────────────────

TERMOS_TECNOLOGIA_PURA = {
    "quantum computing", "topological quantum", "anyon", "photonic", "library science",
    "biblioteconomia", "patents", "smart city", "zero trust", "agent os"
}

CONTEXTO_TECNOLOGIA_VALIDO = {
    "project", "projects", "construction", "industrial", "capex", "contract", "contracts",
    "governance", "decision", "risk", "bim", "digital twin", "productivity", "engineering",
    "management", "portfolio", "pmo", "infraestrutura", "projetos", "contratos", "gestão",
    "governança", "decisão", "risco", "engenharia", "produtividade", "hard science fiction",
    "hard sci-fi", "ficção científica hard"
}

TERMOS_CLAIMS_VALIDOS = {
    "construction", "contract", "contracts", "epc", "fidic", "dispute", "delay", "project",
    "projects", "obra", "obras", "contrato", "contratos", "pleito", "pleitos", "atraso",
    "construção", "construcao"
}

TERMOS_CLAIMS_INVALIDOS = {
    "health insurance", "medical claims", "pharmaceutical", "hospital", "insurance claims",
    "healthcare claims", "patient", "disease", "cancer", "tumor", "tuberculosis", "osteopenia",
    "breast reconstruction", "medical"
}

TERMOS_NEGATIVOS_GENERALISTAS = {
    "idioms": -45, "ielts": -45, "toefl": -45, "toeic": -45, "learn english": -45,
    "alemão": -45, "idiomas": -45, "marketing digital": -22, "mídias sociais": -18,
    "motivação": -30, "frases de sucesso": -35, "autoajuda": -30, "emagrecer": -45,
    "ansiedade": -30, "fantasy": -50, "fantasia": -50, "romance": -35,
    "music teachers": -30, "soil erosion": -25, "rural competitiveness": -20,
    "college music": -35,
}

TERMOS_NEGATIVOS_MEDICOS = {
    "brain tumor": -40, "tumor": -25, "cancer": -25, "tuberculosis": -40,
    "osteopenia": -35, "pharmaceutical": -35, "breast reconstruction": -40,
}


# ─────────────────────────────────────────────────────────────────────────────
# Função principal de pontuação
# ─────────────────────────────────────────────────────────────────────────────

def pontuar_item(
    item: ItemConhecimento,
    ativar_hard_scifi: bool = True,
    pontuacao_minima: int = 55,
    autor_frequente: str | None = None,
) -> ItemConhecimento:
    texto = normalizar_texto(" ".join([
        item.titulo or "", item.resumo_original or "",
        item.rotulo_tema_pt or "", item.id_tema or "", item.fonte or "",
    ]))
    pontuacao = 0
    motivos: list[str] = []

    # ──────────────────────────────────────────────────────────────────────────
    # BRANCH 1 — Hard-scifi: régua exclusiva, sem termos industriais
    # ──────────────────────────────────────────────────────────────────────────
    if ativar_hard_scifi and item.id_tema == "hard_scifi":
        pontuacao += 10
        motivos.append("+10 tópico hard-scifi")

        pontuacao_hard = 0
        for termo, pontos in TERMOS_HARD_SCIFI.items():
            if normalizar_texto(termo) in texto:
                pontuacao_hard += pontos
                motivos.append(f"+{pontos} hard-scifi:{termo}")

        # Artigos acadêmicos NÃO são ficção — penalizar antes de qualquer análise
        if item.categoria == "artigos":
            pontuacao -= 40
            motivos.append("-40 artigo acadêmico no tema hard-scifi (esperado: livro ou conto)")

        if pontuacao_hard >= 10 and item.categoria == "livros":
            pontuacao += pontuacao_hard
            item.hard_scifi = True
        elif pontuacao_hard >= 10:
            pontuacao += pontuacao_hard  # conta os pontos mas não marca como hard_scifi
        else:
            pontuacao -= 35
            motivos.append("-35 sinal hard-scifi fraco ou não evidente")

        for termo in TERMOS_SCIFI_GENERICO:
            if normalizar_texto(termo) in texto:
                pontuacao -= 35
                motivos.append(f"-35 ficção especulativa genérica:{termo}")

        if item.categoria == "livros" and item.isbn:
            pontuacao += 5
            motivos.append("+5 ISBN")
        if item.prioridade == "criativo":
            pontuacao += 3
            motivos.append("+3 prioridade criativa")
        elif item.prioridade == "alavanca":
            pontuacao += 7
            motivos.append("+7 prioridade alavanca")

        if autor_frequente:
            pontuacao += 12
            motivos.append(f"+12 autor frequente na Kindle:{autor_frequente}")

        item.pontuacao_local = max(0, min(100, pontuacao))
        item.motivo_local = "; ".join(motivos[:18]) if motivos else "Sem sinais hard-scifi detectados."
        item.hard_scifi = item.hard_scifi or False
        item.descartado_localmente = item.pontuacao_local < pontuacao_minima
        return item

    # ──────────────────────────────────────────────────────────────────────────
    # BRANCH 2 — Todos os outros temas
    # ──────────────────────────────────────────────────────────────────────────
    eh_industrial = item.id_tema in TEMAS_INDUSTRIAIS or not item.id_tema
    eh_financas = item.id_tema in TEMAS_FINANCAS

    # Termos transversais (todos os temas não-hard-scifi)
    for termo, pontos in TERMOS_NUCLEO_TRANSVERSAL.items():
        if normalizar_texto(termo) in texto:
            pontuacao += pontos
            motivos.append(f"+{pontos} {termo}")

    # Termos industriais — apenas para temas industriais
    if eh_industrial:
        for termo, pontos in TERMOS_NUCLEO_INDUSTRIAL.items():
            if normalizar_texto(termo) in texto:
                pontuacao += pontos
                motivos.append(f"+{pontos} {termo}")

        for termo, pontos in TERMOS_CONTRATOS_FORTES.items():
            if normalizar_texto(termo) in texto:
                pontuacao += pontos
                motivos.append(f"+{pontos} contrato forte:{termo}")

        if "claim" in texto or "claims" in texto:
            tem_contexto_valido = any(normalizar_texto(t) in texto for t in TERMOS_CLAIMS_VALIDOS)
            tem_contexto_invalido = any(normalizar_texto(t) in texto for t in TERMOS_CLAIMS_INVALIDOS)
            if tem_contexto_valido and not tem_contexto_invalido:
                pontuacao += 12
                motivos.append("+12 claims em contexto contratual/construção")
            else:
                pontuacao -= 35
                motivos.append("-35 claims fora de contexto contratual/construção")

    # Termos financeiros — apenas para temas de finanças/ações
    if eh_financas:
        for termo, pontos in TERMOS_FINANCAS_ACOES.items():
            if normalizar_texto(termo) in texto:
                pontuacao += pontos
                motivos.append(f"+{pontos} financas:{termo}")

    # Tecnologia pura — filtro de contexto (apenas temas industriais e IA)
    tecnologia_pura = any(normalizar_texto(t) in texto for t in TERMOS_TECNOLOGIA_PURA)
    contexto_valido = any(normalizar_texto(t) in texto for t in CONTEXTO_TECNOLOGIA_VALIDO)
    if tecnologia_pura and not contexto_valido:
        pontuacao -= 35
        motivos.append("-35 tecnologia pura sem aplicação direta ao eixo do usuário")
    elif tecnologia_pura and contexto_valido:
        pontuacao -= 8
        motivos.append("-8 tecnologia abstrata, mas com possível conexão")

    # Penalidades generalistas
    for termo, pontos in TERMOS_NEGATIVOS_GENERALISTAS.items():
        if normalizar_texto(termo) in texto:
            pontuacao += pontos
            motivos.append(f"{pontos} penalidade:{termo}")

    # Penalidades médicas (só se não houver contexto industrial/gestão)
    if not contexto_valido and not any(normalizar_texto(t) in texto for t in TERMOS_CLAIMS_VALIDOS):
        for termo, pontos in TERMOS_NEGATIVOS_MEDICOS.items():
            if normalizar_texto(termo) in texto:
                pontuacao += pontos
                motivos.append(f"{pontos} penalidade médica:{termo}")

    # Penalidades sci-fi genérico (válido fora do branch hard_scifi para
    # itens mal classificados que contenham esses termos)
    for termo in TERMOS_SCIFI_GENERICO:
        if normalizar_texto(termo) in texto:
            pontuacao -= 35
            motivos.append(f"-35 ficção especulativa genérica:{termo}")

    # Bônus de qualidade
    if item.categoria == "artigos" and item.doi:
        pontuacao += 5
        motivos.append("+5 DOI")
    if item.categoria == "livros" and item.isbn:
        pontuacao += 5
        motivos.append("+5 ISBN")

    if item.prioridade == "nucleo":
        pontuacao += 10
        motivos.append("+10 prioridade núcleo")
    elif item.prioridade == "alavanca":
        pontuacao += 7
        motivos.append("+7 prioridade alavanca")
    elif item.prioridade == "criativo":
        pontuacao += 3
        motivos.append("+3 prioridade criativa")

    if autor_frequente:
        pontuacao += 12
        motivos.append(f"+12 autor frequente na Kindle:{autor_frequente}")

    item.pontuacao_local = max(0, min(100, pontuacao))
    item.motivo_local = "; ".join(motivos[:18]) if motivos else "Sem sinais fortes no filtro local."
    item.hard_scifi = False
    item.descartado_localmente = item.pontuacao_local < pontuacao_minima
    return item
