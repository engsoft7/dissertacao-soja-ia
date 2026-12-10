#!/usr/bin/env python3
"""Valida apenas os indicadores recalculáveis com os dados versionados."""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRIAGEM = ROOT / "estudos_triados.csv"
CODIFICACAO = ROOT / "codificacao_53_estudos.csv"

def ler_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def pct(rows, coluna):
    n = len(rows)
    return round(sum(int(r[coluna]) for r in rows) / n * 100)

def main():
    triagem = ler_csv(TRIAGEM)
    incluidos = [r for r in triagem if r.get("DECISAO", "").strip().upper() == "S"]
    assert len(triagem) == 70, f"Esperados 70 registros triados; encontrados {len(triagem)}"
    assert len(incluidos) == 53, f"Esperados 53 incluídos; encontrados {len(incluidos)}"
    recentes = sum(1 for r in incluidos if r.get("ano", "").strip().isdigit() and 2023 <= int(r["ano"]) <= 2025)
    assert recentes == 32, f"Esperados 32 estudos de 2023–2025; encontrados {recentes}"

    subprocess.run([sys.executable, str(ROOT / "03_codifica_estudos.py")], check=True)
    cod = ler_csv(CODIFICACAO)
    assert len(cod) == 53, f"Codificação deveria conter 53 linhas; contém {len(cod)}"
    esperados = {
        "Recorrentes (LSTM/RNN/GRU)": 42,
        "CNN": 38,
        "Random Forest": 34,
        "Climáticas": 43,
        "RMSE": 34,
        "MAE": 19,
    }
    for coluna, esperado in esperados.items():
        observado = pct(cod, coluna)
        assert observado == esperado, f"{coluna}: esperado {esperado}%, observado {observado}%"
        print(f"OK {coluna}: {observado}%")
    print("OK 70 triados; 53 incluídos; 32 publicados entre 2023 e 2025.")
    print("NOTA: este teste não valida os totais do fluxograma PRISMA; eles são conferidos por busca_2026-07-09/confere_busca.py, com os arquivos da busca original.")

if __name__ == "__main__":
    main()
