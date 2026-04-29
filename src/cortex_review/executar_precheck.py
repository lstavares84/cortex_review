from __future__ import annotations

import argparse

from .configuracao import carregar_configuracao
from .precheck import executar_precheck


def main() -> None:
    parser = argparse.ArgumentParser(description="Pré-check do Cortex Review")
    parser.add_argument("--sem-claude", action="store_true")
    parser.add_argument("--sem-fontes", action="store_true")
    parser.add_argument("--testar-email", action="store_true")
    args = parser.parse_args()
    configuracao = carregar_configuracao()
    resultado = executar_precheck(configuracao, testar_claude=not args.sem_claude, testar_fontes=not args.sem_fontes, testar_email=args.testar_email)
    print(resultado.resumo_texto())


if __name__ == "__main__":
    main()
