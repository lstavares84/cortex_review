from __future__ import annotations

import html
import json

from datetime import datetime

from .configuracao import Configuracao, carregar_configuracao
from .core.banco import conectar, exportar_todas_linhas, obter_fim_ultima_execucao


def _v(linha, chave, padrao=""):
    try:
        valor = linha[chave]
        return valor if valor is not None else padrao
    except Exception:
        return padrao


def _score_int(valor) -> int | None:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _formatar_datetime(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso)
        return dt.strftime("%d/%m/%Y às %H:%M")
    except Exception:
        return iso


def gerar_html(configuracao: Configuracao, linhas, ultima_execucao: str | None = None) -> str:
    cards: list[str] = []
    for linha in linhas:
        titulo = html.escape(_v(linha, "titulo"))
        autores = html.escape(_v(linha, "autores", "Autor não identificado"))
        resumo = html.escape(_v(linha, "resumo_pt", "Sem resumo."))
        tema = html.escape(_v(linha, "rotulo_tema_pt"))
        fonte = html.escape(_v(linha, "fonte"))
        categoria = html.escape(_v(linha, "categoria"))
        idioma = html.escape(_v(linha, "idioma"))
        data = html.escape(_v(linha, "data_publicacao", "Data não identificada"))
        status = html.escape(_v(linha, "status_curadoria_llm", ""))
        prioridade = html.escape(_v(linha, "nivel_prioridade", ""))
        score_final = _score_int(_v(linha, "pontuacao_relevancia"))
        score_local = _score_int(_v(linha, "pontuacao_local")) or 0
        score_efetivo = score_final if score_final is not None else score_local
        kindle_ref = html.escape(_v(linha, "titulo_kindle_referencia", "Nenhum"))
        motivo = html.escape(_v(linha, "motivo_relevancia", _v(linha, "motivo_local", "")))
        aplicacao = html.escape(_v(linha, "aplicacao_pratica", ""))
        lacuna = html.escape(_v(linha, "lacuna_preenchida", ""))
        justificativa = html.escape(_v(linha, "justificativa_descarte", ""))
        erro_llm = html.escape(_v(linha, "erro_llm", ""))
        doi = html.escape(_v(linha, "doi", ""))
        isbn = html.escape(_v(linha, "isbn", ""))
        url = html.escape(_v(linha, "url", ""))
        alfabeto = html.escape(_v(linha, "alfabeto_titulo", ""))
        id_tema = html.escape(_v(linha, "id_tema", ""))
        alerta = html.escape(_v(linha, "alerta_idioma", ""))
        # Hard-scifi só faz sentido para livros — artigos acadêmicos não são ficção
        hard = bool(_v(linha, "hard_scifi", 0)) and categoria == "livros"
        kindle = bool(_v(linha, "existe_na_biblioteca", 0))
        descartado = bool(_v(linha, "descartar", 0))
        lido = bool(_v(linha, "lido_em", ""))
        ignorado = bool(_v(linha, "ignorado_em", ""))
        recomendado = (
            not descartado
            and not kindle
            and not ignorado
            and score_efetivo >= configuracao.pontuacao_final_minima_relatorio
        )
        link_html = f'<a href="{url}" target="_blank" rel="noopener">Abrir fonte</a>' if url else "Sem link"
        score_label_final = f"{score_final}/100" if score_final is not None else "—"
        score_label_local = f"{score_local}/100"
        item_id = _v(linha, "id", "")
        item_id_esc = html.escape(str(item_id))
        data_publicacao_iso = _v(linha, "data_publicacao", "") or ""
        primeiro_registro = _v(linha, "primeiro_registro_em", "") or ""

        bloco_marcadores = ""
        if lido:
            bloco_marcadores += '<span class="badge badge-lido">Lido</span>'
        if ignorado:
            bloco_marcadores += '<span class="badge badge-ignorado">Ignorado</span>'
        if hard:
            bloco_marcadores += '<span class="badge badge-hard">Hard-scifi</span>'
        if kindle:
            bloco_marcadores += '<span class="badge badge-kindle">Kindle</span>'

        details_aberto = "open" if descartado or ignorado else ""

        cards.append(
            f"""
            <article class="card cat-{categoria} idioma-{idioma}{' hard' if hard else ''}{' kindle' if kindle else ''}{' descartado' if descartado else ''}{' lido' if lido else ''}{' ignorado' if ignorado else ''}{' recomendado' if recomendado else ' monitorar'}"
                     data-id="{item_id_esc}"
                     data-categoria="{categoria}"
                     data-idioma="{idioma}"
                     data-tema="{tema.lower()}"
                     data-tema-id="{id_tema}"
                     data-status="{status}"
                     data-recomendado="{str(recomendado).lower()}"
                     data-descartado="{str(descartado).lower()}"
                     data-kindle="{str(kindle).lower()}"
                     data-hard="{str(hard).lower()}"
                     data-lido="{str(lido).lower()}"
                     data-ignorado="{str(ignorado).lower()}"
                     data-score="{score_efetivo}"
                     data-data-publicacao="{html.escape(data_publicacao_iso)}"
                     data-primeiro-registro="{html.escape(primeiro_registro)}">
              <div class="meta">
                <span>{idioma}</span>
                <span>{categoria}</span>
                <span>{data}</span>
                <span>{fonte}</span>
                <span>{tema}</span>
                <span>{score_label_final}</span>
                <span>{status}</span>
                {bloco_marcadores}
              </div>
              <h2>{titulo}</h2>
              <p class="authors">{autores}</p>
              <div class="grid">
                <p><strong>Publicado em:</strong> {data}</p>
                <p><strong>Prioridade:</strong> {prioridade or "Não definida"}</p>
                <p><strong>Score local:</strong> {score_label_local}</p>
                <p><strong>Score final:</strong> {score_label_final}</p>
                <p><strong>Alfabeto:</strong> {alfabeto}</p>
                <p><strong>Flag Kindle:</strong> {"Sim" if kindle else "Não"}</p>
                <p class="wide"><strong>Título Kindle relacionado:</strong> {kindle_ref}</p>
                <p><strong>DOI:</strong> {doi or "Não informado"}</p>
                <p><strong>ISBN:</strong> {isbn or "Não informado"}</p>
                <p class="wide"><strong>Link:</strong> {link_html}</p>
              </div>
              {f'<p class="alerta"><strong>Alerta:</strong> {alerta}</p>' if alerta else ''}
              <p><strong>Resumo:</strong> {resumo}</p>
              <details {details_aberto}>
                <summary>Rastreabilidade da decisão</summary>
                <p><strong>Motivo de relevância:</strong> {motivo or "Não informado"}</p>
                <p><strong>Aplicação prática:</strong> {aplicacao or "Não informada"}</p>
                <p><strong>Lacuna:</strong> {lacuna or "Não informada"}</p>
                <p><strong>Justificativa de descarte:</strong> {justificativa or "Não se aplica"}</p>
                <p><strong>Erro LLM:</strong> {erro_llm or "Nenhum"}</p>
              </details>
              <div class="acoes">
                <button data-acao="lido" type="button">Marcar como lido</button>
                <button data-acao="ignorado" type="button">Ignorar</button>
              </div>
            </article>
            """
        )

    paginacao = max(10, configuracao.painel_paginacao)

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Cortex Review</title>
<style>
:root {{ color-scheme: light; }}
body {{ font-family: -apple-system, Segoe UI, Arial, sans-serif; margin: 0; background: #f4f4f4; color: #222; }}
header {{ background: #111; color: white; padding: 24px; }}
header h1 {{ margin: 0; font-size: 22px; }}
header .stats {{ color: #ddd; font-size: 13px; }}
main {{ max-width: 1200px; margin: 0 auto; padding: 16px; }}
.controls {{ position: sticky; top: 0; z-index: 5; background: #f4f4f4; border-bottom: 1px solid #ddd; padding: 10px 0; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
.controls button {{ border: 1px solid #bbb; background: white; border-radius: 999px; padding: 6px 11px; cursor: pointer; font-size: 13px; }}
.controls button.active {{ background: #111; color: white; border-color: #111; }}
.controls .grupo {{ display: flex; gap: 4px; padding: 0 6px; border-right: 1px solid #ccc; }}
.controls .grupo:last-child {{ border-right: 0; }}
.controls select, .controls input {{ font-size: 13px; padding: 6px 10px; border-radius: 999px; border: 1px solid #bbb; background: white; }}
.controls .search {{ min-width: 220px; }}
.card {{ background: white; border-radius: 14px; padding: 16px; margin-bottom: 14px; box-shadow: 0 2px 10px rgba(0,0,0,.06); }}
.card.descartado {{ opacity: .75; border-left: 6px solid #888; }}
.card.recomendado {{ border-left: 6px solid #111; }}
.card.lido {{ background: #fafafa; }}
.card.ignorado {{ opacity: .55; }}
.meta {{ display: flex; flex-wrap: wrap; gap: 6px; color: #555; font-size: 12px; margin-bottom: 8px; }}
.meta span {{ background: #eee; border-radius: 999px; padding: 4px 8px; }}
.meta .badge {{ font-weight: bold; }}
.badge-lido {{ background: #e6f3ff; color: #034f8f; }}
.badge-ignorado {{ background: #f2f2f2; color: #666; }}
.badge-hard {{ background: #efe5ff; color: #4a1f9c; }}
.badge-kindle {{ background: #fff4d6; color: #6b4f00; }}
h2 {{ margin: 0 0 4px; font-size: 19px; }}
.authors {{ color: #555; font-size: 13px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 4px 16px; background: #fafafa; border-radius: 10px; padding: 10px; font-size: 13px; }}
.wide {{ grid-column: 1 / -1; }}
.alerta {{ background: #fff3cd; border: 1px solid #ffe69c; padding: 8px; border-radius: 10px; }}
details {{ margin-top: 10px; }}
summary {{ cursor: pointer; font-weight: bold; }}
.acoes {{ margin-top: 10px; display: flex; gap: 8px; }}
.acoes button {{ border: 1px solid #bbb; background: white; border-radius: 999px; padding: 5px 10px; cursor: pointer; font-size: 12px; }}
.acoes button.feito {{ background: #e6f3ff; }}
.hidden {{ display: none !important; }}
.pagination {{ display: flex; justify-content: center; gap: 8px; padding: 16px 0; }}
.pagination button {{ border: 1px solid #bbb; background: white; border-radius: 999px; padding: 6px 12px; cursor: pointer; }}
.pagination button.active {{ background: #111; color: white; border-color: #111; }}
.empty {{ padding: 40px; text-align: center; color: #888; }}
footer {{ background: #111; color: #aaa; text-align: center; padding: 18px; font-size: 12px; margin-top: 32px; }}
footer a {{ color: #ccc; text-decoration: none; }}
footer a:hover {{ color: white; }}
footer .sep {{ margin: 0 10px; color: #555; }}
</style>
</head>
<body>
<header>
<h1>Cortex Review</h1>
<p class="stats">Itens no painel: {len(linhas)} &middot; relatório mínimo: {configuracao.pontuacao_final_minima_relatorio}/100 &middot; Última execução: {_formatar_datetime(ultima_execucao)}</p>
</header>
<main>
<div class="controls">
  <input id="search" class="search" placeholder="Buscar título, autor, tema, fonte..." oninput="aplicar()">
  <div class="grupo" data-tipo="exibicao">
    <button data-filter="todos" class="active">TODOS</button>
    <button data-filter="recomendado">Recomendados</button>
    <button data-filter="monitorar">Monitorar</button>
    <button data-filter="descartado">Descartados</button>
    <button data-filter="lido">Lidos</button>
  </div>
  <div class="grupo" data-tipo="categoria">
    <button data-filter="livros">Livros</button>
    <button data-filter="artigos">Artigos</button>
  </div>
  <div class="grupo" data-tipo="idioma">
    <button data-filter="pt">Português</button>
    <button data-filter="en">Inglês</button>
  </div>
  <select id="filtro_tema" onchange="aplicarTema()">
    <option value="">Todos os temas</option>
    <option value="projetos_industriais_capex">Projetos industriais, CAPEX e execução</option>
    <option value="contratos_claims_governanca">Contratos, pleitos, governança e mudanças</option>
    <option value="portfolio_pmo_estrategia">Portfólio, PMO e estratégia executiva</option>
    <option value="ia_dados_analytics">IA, dados, analytics</option>
    <option value="bim">BIM</option>
    <option value="automacao">Automação</option>
    <option value="lideranca_tecnica_decisao">Liderança técnica, decisão e influência</option>
    <option value="financas_acoes_mercado">Finanças, mercado, ações e fusion analysis</option>
    <option value="futuro_tecnologia_humanidade">Futuro, tecnologia e humanidade</option>
    <option value="hard_scifi">Hard-scifi e ficção científica</option>
  </select>
  <div class="grupo" data-tipo="kindle">
    <button data-filter="sim">Flag Kindle</button>
  </div>
  <select id="periodo" onchange="aplicarPeriodo()">
    <option value="">Qualquer data</option>
    <option value="7">Última semana</option>
    <option value="14">2 semanas</option>
    <option value="21">3 semanas</option>
    <option value="30">1 mês</option>
    <option value="90">1 trimestre</option>
    <option value="180">1 semestre</option>
    <option value="365">Último ano</option>
  </select>
  <select id="ordenacao" onchange="aplicar()">
    <option value="score">Ordenar: relevância ↓</option>
    <option value="data">Ordenar: data publicação ↓</option>
    <option value="recente">Ordenar: registrado recente</option>
    <option value="tema">Ordenar: tema</option>
  </select>
</div>
<section id="cards">
{''.join(cards) if cards else '<p class="empty">Nenhum item encontrado.</p>'}
</section>
<div id="pagination" class="pagination"></div>
</main>
<footer>
  <strong>Cortex Review v1.0</strong> &mdash; by <strong>Lucas S. Tavares</strong>
  <span class="sep">|</span>
  <a href="https://x.com/lstavares84" target="_blank" rel="noopener">X @lstavares84</a>
  <span class="sep">|</span>
  <a href="https://www.linkedin.com/in/tavareslucas/" target="_blank" rel="noopener">LinkedIn</a>
  <span class="sep">|</span>
  <a href="https://github.com/lstavares84" target="_blank" rel="noopener">GitHub</a>
  <span class="sep">|</span>
  <a href="https://buymeacoffee.com/lstavares84" target="_blank" rel="noopener">☕ Buy me a coffee</a>
</footer>
<script>
const PAGINACAO = {paginacao};
const STORAGE_KEY = 'cortex-review:filtros';
const MARCAS_KEY = 'cortex-review:marcas';

const filtrosAtivos = {{
  exibicao: 'todos',
  categoria: null,
  idioma: null,
  temaId: null,
  kindle: null,
  periodo: null,
}};

function parseDateSafe(str) {{
  if (!str || str === 'Data não identificada') return null;
  if (/^\d{{4}}$/.test(str)) return new Date(str + '-01-01');
  if (/^\d{{4}}-\d{{2}}$/.test(str)) return new Date(str + '-01');
  const d = new Date(str);
  return isNaN(d.getTime()) ? null : d;
}}
let pagina = 0;

const marcas = (function() {{
  try {{ return JSON.parse(localStorage.getItem(MARCAS_KEY) || '{{}}'); }}
  catch (_) {{ return {{}}; }}
}})();

function salvarFiltros() {{
  try {{
    localStorage.setItem(STORAGE_KEY, JSON.stringify({{
      filtros: filtrosAtivos,
      ordenacao: document.getElementById('ordenacao').value,
      periodo: document.getElementById('periodo').value,
      temaId: document.getElementById('filtro_tema').value,
      busca: document.getElementById('search').value,
    }}));
  }} catch (_) {{}}
}}

function carregarFiltros() {{
  try {{
    const dados = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
    if (!dados) return;
    Object.assign(filtrosAtivos, dados.filtros || {{}});
    if (dados.ordenacao) document.getElementById('ordenacao').value = dados.ordenacao;
    if (dados.periodo) {{ document.getElementById('periodo').value = dados.periodo; filtrosAtivos.periodo = dados.periodo || null; }}
    if (dados.temaId) {{ document.getElementById('filtro_tema').value = dados.temaId; filtrosAtivos.temaId = dados.temaId || null; }}
    if (dados.busca) document.getElementById('search').value = dados.busca;
    document.querySelectorAll('.controls button[data-filter]').forEach(botao => {{
      const grupo = botao.parentElement.dataset.tipo;
      if (filtrosAtivos[grupo] === botao.dataset.filter || (grupo === 'exibicao' && filtrosAtivos.exibicao === botao.dataset.filter)) {{
        botao.classList.add('active');
      }}
    }});
  }} catch (_) {{}}
}}

function aplicarPeriodo() {{
  filtrosAtivos.periodo = document.getElementById('periodo').value || null;
  pagina = 0;
  aplicar();
}}

function aplicarTema() {{
  filtrosAtivos.temaId = document.getElementById('filtro_tema').value || null;
  pagina = 0;
  aplicar();
}}

document.querySelectorAll('.controls button[data-filter]').forEach(botao => {{
  botao.addEventListener('click', () => {{
    const grupo = botao.parentElement.dataset.tipo;
    const valor = botao.dataset.filter;
    if (grupo === 'exibicao') {{
      filtrosAtivos.exibicao = valor;
      botao.parentElement.querySelectorAll('button').forEach(b => b.classList.toggle('active', b === botao));
    }} else {{
      const ativo = filtrosAtivos[grupo] === valor;
      filtrosAtivos[grupo] = ativo ? null : valor;
      botao.parentElement.querySelectorAll('button').forEach(b => b.classList.toggle('active', !ativo && b === botao));
    }}
    pagina = 0;
    aplicar();
  }});
}});

function passaFiltros(card) {{
  const exibicao = filtrosAtivos.exibicao;
  if (exibicao === 'recomendado' && card.dataset.recomendado !== 'true') return false;
  if (exibicao === 'monitorar' && (card.dataset.recomendado === 'true' || card.dataset.descartado === 'true')) return false;
  if (exibicao === 'descartado' && card.dataset.descartado !== 'true') return false;
  if (exibicao === 'lido' && card.dataset.lido !== 'true') return false;

  if (filtrosAtivos.categoria && card.dataset.categoria !== filtrosAtivos.categoria) return false;
  if (filtrosAtivos.idioma && card.dataset.idioma !== filtrosAtivos.idioma) return false;

  if (filtrosAtivos.temaId) {{
    const v = filtrosAtivos.temaId;
    const tid = card.dataset.temaId || '';
    const tlbl = card.dataset.tema || '';
    let temaOk = false;
    if (v === 'hard_scifi') {{
      temaOk = card.dataset.hard === 'true' || tid === 'hard_scifi';
    }} else if (v === 'ia_dados_analytics') {{
      temaOk = tid === 'ia_dados_analytics' || tid === 'ia_dados_bim_automacao'
             || (tlbl.includes('ia') && tlbl.includes('dados'));
    }} else if (v === 'bim') {{
      temaOk = tid === 'bim'
             || (tlbl.includes('bim') && tid !== 'ia_dados_analytics' && tid !== 'automacao');
    }} else if (v === 'automacao') {{
      temaOk = tid === 'automacao' || tlbl.includes('automa');
    }} else if (v === 'financas_acoes_mercado') {{
      temaOk = tid === 'financas_acoes_mercado' || tid === 'financas_comportamentais_mercado'
             || tlbl.includes('finan');
    }} else {{
      temaOk = tid === v;
    }}
    if (!temaOk) return false;
  }}

  if (filtrosAtivos.kindle === 'sim' && card.dataset.kindle !== 'true') return false;

  if (filtrosAtivos.periodo) {{
    const dias = parseInt(filtrosAtivos.periodo, 10);
    const dataCard = parseDateSafe(card.dataset.dataPublicacao || '');
    if (!dataCard) return false;
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - dias);
    if (dataCard < cutoff) return false;
  }}

  if (card.dataset.ignorado === 'true' && filtrosAtivos.exibicao !== 'descartado' && filtrosAtivos.exibicao !== 'lido') return false;

  const busca = document.getElementById('search').value.toLowerCase().trim();
  if (busca) {{
    const texto = card.innerText.toLowerCase();
    if (!texto.includes(busca)) return false;
  }}
  return true;
}}

function comparador(criterio) {{
  if (criterio === 'data') {{
    return (a, b) => (b.dataset.dataPublicacao || '').localeCompare(a.dataset.dataPublicacao || '');
  }}
  if (criterio === 'recente') {{
    return (a, b) => (b.dataset.primeiroRegistro || '').localeCompare(a.dataset.primeiroRegistro || '');
  }}
  if (criterio === 'tema') {{
    return (a, b) => (a.dataset.tema || '').localeCompare(b.dataset.tema || '');
  }}
  return (a, b) => Number(b.dataset.score) - Number(a.dataset.score);
}}

function aplicar() {{
  salvarFiltros();
  const cards = Array.from(document.querySelectorAll('.card'));
  cards.forEach(c => c.classList.add('hidden'));
  const visiveis = cards.filter(passaFiltros);
  const ord = document.getElementById('ordenacao').value;
  visiveis.sort(comparador(ord));
  const container = document.getElementById('cards');
  visiveis.forEach(c => container.appendChild(c));
  const totalPaginas = Math.max(1, Math.ceil(visiveis.length / PAGINACAO));
  if (pagina >= totalPaginas) pagina = 0;
  visiveis.forEach((c, indice) => {{
    const dentro = indice >= pagina * PAGINACAO && indice < (pagina + 1) * PAGINACAO;
    c.classList.toggle('hidden', !dentro);
  }});
  renderizarPaginacao(totalPaginas, visiveis.length);
}}

function renderizarPaginacao(total, totalVisiveis) {{
  const cont = document.getElementById('pagination');
  cont.innerHTML = '';
  if (totalVisiveis === 0) {{
    cont.innerHTML = '<p class="empty">Nenhum item bate com os filtros atuais.</p>';
    return;
  }}
  if (total <= 1) return;
  for (let indice = 0; indice < total; indice++) {{
    const botao = document.createElement('button');
    botao.textContent = String(indice + 1);
    if (indice === pagina) botao.classList.add('active');
    botao.addEventListener('click', () => {{ pagina = indice; aplicar(); window.scrollTo({{ top: 0, behavior: 'smooth' }}); }});
    cont.appendChild(botao);
  }}
}}

function aplicarMarcasIniciais() {{
  document.querySelectorAll('.card').forEach(card => {{
    const id = card.dataset.id;
    const marca = marcas[id];
    if (!marca) return;
    if (marca.lido) {{
      card.dataset.lido = 'true';
      card.classList.add('lido');
    }}
    if (marca.ignorado) {{
      card.dataset.ignorado = 'true';
      card.classList.add('ignorado');
    }}
  }});
}}

document.querySelectorAll('.acoes button').forEach(botao => {{
  botao.addEventListener('click', () => {{
    const card = botao.closest('.card');
    if (!card) return;
    const id = card.dataset.id;
    const acao = botao.dataset.acao;
    marcas[id] = marcas[id] || {{}};
    if (acao === 'lido') {{
      marcas[id].lido = !marcas[id].lido;
      card.dataset.lido = marcas[id].lido ? 'true' : 'false';
      card.classList.toggle('lido', !!marcas[id].lido);
    }} else if (acao === 'ignorado') {{
      marcas[id].ignorado = !marcas[id].ignorado;
      card.dataset.ignorado = marcas[id].ignorado ? 'true' : 'false';
      card.classList.toggle('ignorado', !!marcas[id].ignorado);
    }}
    botao.classList.toggle('feito', !!marcas[id][acao]);
    try {{ localStorage.setItem(MARCAS_KEY, JSON.stringify(marcas)); }} catch (_) {{}}
    aplicar();
  }});
}});

carregarFiltros();
aplicarMarcasIniciais();
aplicar();
</script>
</body>
</html>"""


def gerar_painel(configuracao: Configuracao | None = None, conexao=None):
    if configuracao is None:
        configuracao = carregar_configuracao()
    fechar_no_fim = False
    if conexao is None:
        conexao = conectar(configuracao.caminho_banco)
        fechar_no_fim = True
    try:
        linhas = exportar_todas_linhas(conexao)
        ultima_execucao = obter_fim_ultima_execucao(conexao)
        documento = gerar_html(configuracao, linhas, ultima_execucao)
        caminho = configuracao.raiz_projeto / "dados" / "painel" / "cortex_review.html"
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(documento, encoding="utf-8")
        return caminho
    finally:
        if fechar_no_fim:
            conexao.close()


def main() -> None:
    caminho = gerar_painel()
    print(f"Painel gerado em: {caminho}")


if __name__ == "__main__":
    main()
