#!/usr/bin/env python3
"""Compara convergência e métricas do MLP nos estados publicados.

Não altera os hiperparâmetros do produto nem grava caches. Serve para decidir,
com evidência, se o max_iter atual (800) precisa ser aumentado.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

from sklearn.exceptions import ConvergenceWarning

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "software" / "dashboard_web"))
sys.path.insert(0, str(ROOT / "software" / "api_backend"))

import model
import estados


def main() -> int:
    original = dict(model.HIPERPARAMETROS)
    resultados = []
    try:
        for estado in estados.disponiveis():
            dados = model.carregar(str(estado.base))
            for max_iter in (800, 1600):
                model.HIPERPARAMETROS["max_iter"] = max_iter
                with warnings.catch_warnings(record=True) as avisos:
                    warnings.simplefilter("always", ConvergenceWarning)
                    estimador = model.Estimador().treinar(dados)
                    metricas = estimador.validar(dados)
                convergencia = [a for a in avisos if issubclass(a.category, ConvergenceWarning)]
                item = {
                    "uf": estado.uf,
                    "estado": estado.nome,
                    "max_iter": max_iter,
                    "avisos_convergencia": len(convergencia),
                    "iteracoes_treino_final": int(estimador.modelo.n_iter_),
                    "metricas": metricas,
                }
                resultados.append(item)
                print(json.dumps(item, ensure_ascii=False, sort_keys=True), flush=True)
    finally:
        model.HIPERPARAMETROS.clear()
        model.HIPERPARAMETROS.update(original)

    por_estado = {}
    for item in resultados:
        por_estado.setdefault(item["uf"], {})[item["max_iter"]] = item

    print("\nResumo comparativo:")
    if set(por_estado) != {"PA", "MT", "MA", "TO", "RO"}:
        print(f"Conjunto de estados inesperado: {sorted(por_estado)}", flush=True)
        return 1

    avisos_restantes = []
    for uf, versoes in por_estado.items():
        base, candidato = versoes[800], versoes[1600]
        rmse_base = base["metricas"]["rmse"]
        rmse_candidato = candidato["metricas"]["rmse"]
        delta = rmse_candidato - rmse_base
        print(
            f'{uf}: avisos 800={base["avisos_convergencia"]}, '
            f'1600={candidato["avisos_convergencia"]}; '
            f'RMSE 800={rmse_base:.4f}, 1600={rmse_candidato:.4f}, '
            f'delta={delta:+.4f}; '
            f'R² 800={base["metricas"]["r2"]:.5f}, '
            f'1600={candidato["metricas"]["r2"]:.5f}',
            flush=True,
        )
        if candidato["avisos_convergencia"]:
            avisos_restantes.append(uf)

    if avisos_restantes:
        print(f"Convergência não resolvida em: {', '.join(avisos_restantes)}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
