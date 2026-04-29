import sys
from pathlib import Path

sys.path.insert(0, "src")
try:
    from cortex_review.core.banco import conectar, obter_data_ultima_execucao
    banco = Path("dados/banco/cortex_review.db")
    conn = conectar(banco)
    r = obter_data_ultima_execucao(conn)
    conn.close()
    print("semanal" if r else "primeira-varredura")
except Exception:
    print("primeira-varredura")
