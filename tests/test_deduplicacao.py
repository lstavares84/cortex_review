from cortex_review.core.deduplicacao import deduplicar_pares_finalistas, preencher_hash
from cortex_review.core.modelos import ItemConhecimento


def test_deduplica_por_titulo_mesmo_sem_doi():
    a = ItemConhecimento("AICOS: A Governance-First Mathematical Framework", ["Autor"], "2025", "en", "artigos", "OpenAlex")
    b = ItemConhecimento("AICOS: A Governance-First Mathematical Framework", ["Outro"], "2026", "en", "artigos", "Crossref")
    pares = deduplicar_pares_finalistas([(a, object()), (b, object())])
    assert len(pares) == 1
