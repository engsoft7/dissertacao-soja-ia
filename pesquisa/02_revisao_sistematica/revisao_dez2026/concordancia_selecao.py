# -*- coding: utf-8 -*-
"""
Acordo entre a seleção original dos 70 estudos triados e a segunda codificação,
cega, feita em 6/12/2026 (ver segunda_codificacao_protocolo.md).

Confere que a tabela cobre os 70 triados, que a decisão original registrada é a
de ../estudos_triados.csv, e calcula o acordo simples e o kappa de Cohen. Sai
com erro se os números não baterem com os de resultados.json.

Uso:  python concordancia_selecao.py
"""
import csv
import json
import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
TRIADOS = os.path.join(AQUI, '..', 'estudos_triados.csv')
SEGUNDA = os.path.join(AQUI, 'segunda_codificacao_70.csv')
RESULTADOS = os.path.join(AQUI, 'resultados.json')


def ler(caminho):
    with open(caminho, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def kappa(pares):
    n = len(pares)
    po = sum(a == b for a, b in pares) / n
    rotulos = {x for p in pares for x in p}
    pe = sum((sum(a == k for a, _ in pares) / n) * (sum(b == k for _, b in pares) / n)
             for k in rotulos)
    return po, (po - pe) / (1 - pe)


def main():
    triados = {r['doi'].strip().lower(): r['DECISAO'] for r in ler(TRIADOS)}
    seg = ler(SEGUNDA)
    assert len(seg) == len(triados) == 70, (len(seg), len(triados))
    assert len({r['id'] for r in seg}) == 70
    assert {r['doi'].lower() for r in seg} == set(triados)
    for r in seg:
        assert r['decisao_original'] == triados[r['doi'].lower()], r['doi']
        assert r['decisao_segunda'] in ('S', 'N'), r['id']
        assert (r['criterio_segunda'] == '') == (r['decisao_segunda'] == 'S'), r['id']

    pares = [(r['decisao_original'], r['decisao_segunda']) for r in seg]
    po, k = kappa(pares)
    tabela = Counter(pares)
    acordo = sum(a == b for a, b in pares)
    print('                 segunda S  segunda N')
    for o in 'SN':
        print(f'  original {o}      {tabela[(o, "S")]:>6}     {tabela[(o, "N")]:>6}')
    print(f'\nacordo: {acordo} de 70 ({po:.1%}); kappa de Cohen: {k:.2f}')
    disc = [r for r in seg if r['decisao_original'] != r['decisao_segunda']]
    print('\ndiscordâncias por critério da segunda codificação:',
          dict(Counter(r['criterio_segunda'] or 'inclui' for r in disc)))

    res = json.load(open(RESULTADOS, encoding='utf-8'))['segunda_codificacao_cega_70']
    falhas = []
    if res['acordo'] != acordo:
        falhas.append(f'acordo {acordo}, resultados.json diz {res["acordo"]}')
    if round(k, 2) != res['kappa_de_cohen']:
        falhas.append(f'kappa {k:.2f}, resultados.json diz {res["kappa_de_cohen"]}')
    if res['discordancias'] != len(disc):
        falhas.append(f'{len(disc)} discordâncias, resultados.json diz {res["discordancias"]}')
    if falhas:
        print('\nNÃO CONFERE:\n  ' + '\n  '.join(falhas))
        return 1
    print('\nOK: o acordo e o kappa conferem com resultados.json.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
