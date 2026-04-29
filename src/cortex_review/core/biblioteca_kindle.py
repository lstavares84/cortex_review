from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from cortex_review.util.texto import normalizar_texto, limpar_markup


@dataclass
class ResultadoBiblioteca:
    existe: bool
    nivel_redundancia: str
    titulo_semelhante: str | None
    motivo: str


class BibliotecaKindle:
    def __init__(self, caminho: Path) -> None:
        self.caminho = caminho
        self.texto_bruto = caminho.read_text(encoding="utf-8", errors="ignore") if caminho.exists() else ""
        self.titulos_conhecidos = self._extrair_titulos_candidatos()
        self.autores_frequentes = self._extrair_autores_frequentes()

    def _extrair_titulos_candidatos(self) -> dict[str, str]:
        titulos: dict[str, str] = {}
        if not self.texto_bruto:
            return titulos
        ignorar = {
            "mais ações", "excluir", "entregar ou remover do dispositivo", "dispositivo", "dispositivos",
            "em", "lido", "download disponível em formatos adicionais", "atualização disponível",
        }
        for linha in [l.strip() for l in self.texto_bruto.splitlines() if l.strip()]:
            limpa = limpar_markup(linha)
            normalizada = normalizar_texto(limpa)
            if not normalizada or normalizada in ignorar:
                continue
            if normalizada.startswith("adquirido em") or normalizada.startswith("emprestado em"):
                continue
            if len(normalizada) < 8:
                continue
            titulos[normalizada] = limpa
        return titulos

    def _extrair_autores_frequentes(self, minimo: int = 2) -> set[str]:
        """Extrai autores que aparecem em >= ``minimo`` itens da Kindle.

        Heurística simples: linhas que começam com 'Por ', 'By ' ou 'de ' e têm
        até 6 palavras viram candidato a autor. Útil para bonificar novos itens
        do mesmo autor.
        """
        if not self.texto_bruto:
            return set()
        candidatos: list[str] = []
        for linha in self.texto_bruto.splitlines():
            limpa = limpar_markup(linha).strip()
            if not limpa:
                continue
            normalizada = normalizar_texto(limpa)
            for prefixo in ("por ", "by ", "de "):
                if normalizada.startswith(prefixo):
                    nome = limpa.split(None, 1)[1] if " " in limpa else ""
                    if nome and 2 <= len(nome.split()) <= 6:
                        candidatos.append(normalizar_texto(nome))
                    break
        contagem = Counter(candidatos)
        return {nome for nome, contador in contagem.items() if contador >= minimo and nome}

    def autor_e_frequente(self, autores: list[str]) -> str | None:
        for autor in autores or []:
            if normalizar_texto(autor) in self.autores_frequentes:
                return autor
        return None

    def comparar(self, titulo: str, autores: list[str]) -> ResultadoBiblioteca:
        # Autor frequente na biblioteca → item provavelmente do mesmo autor que o usuário já acompanha.
        autor_match = self.autor_e_frequente(autores)
        if autor_match:
            return ResultadoBiblioteca(True, "médio", None, f"Autor '{autor_match}' frequente na biblioteca Kindle.")

        titulo_normalizado = normalizar_texto(titulo)
        if not titulo_normalizado:
            return ResultadoBiblioteca(False, "baixo", None, "Título vazio.")
        if titulo_normalizado in self.titulos_conhecidos:
            return ResultadoBiblioteca(True, "alto", self.titulos_conhecidos[titulo_normalizado], "Título encontrado diretamente na biblioteca Kindle.")

        palavras = set(titulo_normalizado.split())
        if len(palavras) >= 3:
            melhor_titulo = None
            melhor_sobreposicao = 0.0
            for titulo_conhecido_norm, titulo_original in self.titulos_conhecidos.items():
                palavras_conhecidas = set(titulo_conhecido_norm.split())
                if not palavras_conhecidas:
                    continue
                uniao = palavras | palavras_conhecidas
                sobreposicao = len(palavras & palavras_conhecidas) / max(len(uniao), 1)
                if sobreposicao > melhor_sobreposicao:
                    melhor_sobreposicao = sobreposicao
                    melhor_titulo = titulo_original
            if melhor_sobreposicao >= 0.75:
                return ResultadoBiblioteca(True, "alto", melhor_titulo, "Título muito semelhante a item existente.")
            if melhor_sobreposicao >= 0.55:
                return ResultadoBiblioteca(False, "médio", melhor_titulo, "Título parcialmente semelhante a item existente.")
        return ResultadoBiblioteca(False, "baixo", None, "Sem correspondência relevante na biblioteca.")
