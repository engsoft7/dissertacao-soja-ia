# -*- coding: utf-8 -*-
"""
Taxa de repetição da produtividade oficial nas bases da Tabela 2 do artigo do
NDAE (o protocolo da Tabela 6 no Pará e nos estados vizinhos da Amazônia Legal).

A repetição é a fração dos pares de safras sucessivas do mesmo município em que
a produtividade da PAM é idêntica. "Sucessivas" quer dizer safra t e safra t−1,
as duas na base. As bases são as mesmas de 06_amazonia_legal.py (registros com
PAM, soja na máscara e as onze variáveis) e a do Pará é a da dissertação.

Grava também a variante que compara registros seguidos do município mesmo
quando falta uma safra entre eles, a conta de 09_tamanho_ou_repeticao.py, para
explicar a pequena diferença entre os dois arquivos (no Maranhão, 9,5% e 9,6%).

Uso:   python 11_repeticao_amazonia_legal.py
Saída: repeticao_amazonia_legal.json
"""
import importlib.util
import json
import os

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
ESTADOS = ['MA', 'MT', 'RO', 'TO']


def repeticao(df):
    mun = df.municipio.values
    anos = df.ano.values
    y = df.rendimento_kg_ha.values.astype(float)
    valor = {(u, a): v for u, a, v in zip(mun, anos, y)}
    pares = [(valor[(u, a - 1)], v) for u, a, v in zip(mun, anos, y) if (u, a - 1) in valor]
    iguais = sum(p == q for p, q in pares)
    seguidos = repetidos = 0
    for u in pd.unique(mun):
        v = y[mun == u]
        repetidos += int((np.diff(v) == 0).sum())
        seguidos += len(v) - 1
    return {
        'registros': len(df),
        'municipios': int(df.municipio.nunique()),
        'pares_de_safras_sucessivas': len(pares),
        'pares_repetidos': int(iguais),
        'repeticao_%': round(iguais / len(pares) * 100, 1),
        'variante_registros_seguidos': {
            'pares': seguidos, 'repetidos': repetidos,
            'repeticao_%': round(repetidos / seguidos * 100, 1)},
    }


def main():
    spec = importlib.util.spec_from_file_location('amazonia_legal', os.path.join(AQUI, '06_amazonia_legal.py'))
    al = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(al)
    m = al.busca()
    bases = {'PA': m.carrega()}
    for uf in ESTADOS:
        bases[uf] = al.base_do_estado(uf, m)[0]
    junto = pd.concat([b.assign(municipio=b.municipio + ('' if uf != 'PA' else ' - PA'))
                       for uf, b in bases.items()], ignore_index=True)
    saida = {
        'nota': ('Repetição = % dos pares de safras sucessivas (t e t−1 na base) do mesmo município '
                 'com produtividade da PAM idêntica, nas bases da Tabela 6 e de 06_amazonia_legal.py. '
                 'A variante compara registros seguidos do município mesmo com safra faltando entre '
                 'eles, como 09_tamanho_ou_repeticao.py.'),
        'estados': {uf: repeticao(b) for uf, b in bases.items()},
        'juntos': repeticao(junto),
    }
    with open(os.path.join(AQUI, 'repeticao_amazonia_legal.json'), 'w', encoding='utf-8') as f:
        json.dump(saida, f, indent=2, ensure_ascii=False)
        f.write('\n')
    for uf, r in list(saida['estados'].items()) + [('juntos', saida['juntos'])]:
        print(f"{uf:7s} {r['registros']:5d} registros  {r['municipios']:3d} municípios  "
              f"repetição {r['repeticao_%']:5.1f}%  (registros seguidos: "
              f"{r['variante_registros_seguidos']['repeticao_%']:.1f}%)")


if __name__ == '__main__':
    main()
