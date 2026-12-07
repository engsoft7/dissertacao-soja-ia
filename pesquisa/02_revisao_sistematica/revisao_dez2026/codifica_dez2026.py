# -*- coding: utf-8 -*-
"""
Recalcula a síntese da revisão na versão de dezembro de 2026 e confere os
números publicados no artigo do V Simpósio Internacional do NDAE.

Por que é uma camada à parte: a codificação original dos 53 estudos
(../codificacao_53_estudos.csv) é a base da dissertação, dos slides da defesa e
do artigo do ERAMIA, já submetido. Ela não muda. Em dezembro de 2026 a revisão
ganhou busca suplementar, leitura integral e segunda codificação da seleção,
que mudaram o conjunto. Este script parte da codificação original e aplica só
as mudanças registradas em alteracoes.csv:

  sai   1 estudo na leitura integral da amostra de 20 (modela só milho)
  sai   5 estudos na segunda codificação cega dos 70 triados (6/12/2026)
  sai   4 estudos na leitura integral dos 48 (6/12/2026)
  entra 1 estudo da busca suplementar (Pereira; Beker; Schmoeller, 2024)

O total passa a 44. O resultado vai para codificacao_dez2026.csv.

A linha de Pereira et al. (2024) em codificacao_inclusoes.csv segue as mesmas
regras dos outros 52: o script aplica os padrões de ../03_codifica_estudos.py
ao título e ao resumo versionados em resumos_inclusoes.json e confere a linha
coluna a coluna.

Uso:  python codifica_dez2026.py
"""
import csv
import importlib.util
import json
import os
import re
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIGINAL = os.path.join(AQUI, '..', 'codificacao_53_estudos.csv')
TRIADOS = os.path.join(AQUI, '..', 'estudos_triados.csv')
REGRAS = os.path.join(AQUI, '..', '03_codifica_estudos.py')
ALTERACOES = os.path.join(AQUI, 'alteracoes.csv')
INCLUSOES = os.path.join(AQUI, 'codificacao_inclusoes.csv')
RESUMOS = os.path.join(AQUI, 'resumos_inclusoes.json')
BUSCA = os.path.join(AQUI, 'busca_suplementar.csv')
RESULTADOS = os.path.join(AQUI, 'resultados.json')
SAIDA = os.path.join(AQUI, 'codificacao_dez2026.csv')

# O que o artigo do NDAE publica (Figura 2 e texto da seção 3), em % dos estudos incluídos.
# Valores da versão de 6/12/2026, com 44 estudos: a segunda codificação cega
# tirou 5 erros da seleção, a leitura integral dos 48 tirou 4 estudos que não
# confirmaram a inclusão, e Pereira et al. (2024) foi codificado pelo resumo.
# Ver o README.
PUBLICADO = {
    'Recorrentes (LSTM/RNN/GRU)': 43, 'CNN': 39, 'Transformer': 18,
    'Random Forest': 43, 'SVR/SVM': 20, 'XGBoost': 23, 'Regressão linear': 20,
    'Rede neural rasa/MLP': 14,
    'Climáticas': 45, 'Manejo': 34, 'Índices espectrais': 34, 'Solo': 23,
    'MODIS': 25, 'Sentinel': 23, 'Landsat': 7, 'Google Earth Engine': 11,
    'RMSE': 41, 'R²': 30, 'MAE': 23, 'MAPE': 7,
}
# Figura 2a do artigo: estudos por ano.
ANOS_PUBLICADOS = {2018: 3, 2019: 3, 2020: 3, 2021: 3, 2022: 5, 2023: 8,
                   2024: 12, 2025: 7}
RECENTES_PUBLICADOS = 27  # estudos de 2023 a 2025, no resumo e na seção 3


def ler(caminho):
    with open(caminho, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def doi(linha):
    return linha['doi'].strip().lower()


def codifica_pelas_regras(titulo, resumo):
    """Aplica as regras do 03 a um título e resumo, como o 03 faz com os 53."""
    spec = importlib.util.spec_from_file_location('regras03', REGRAS)
    regras = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(regras)
    texto = regras.sem_acento(titulo + ' ' + resumo)
    return {rotulo: int(any(re.search(x, texto) for x in padroes))
            for _, categorias in regras.BLOCOS
            for rotulo, padroes in categorias.items()}


def main():
    original = ler(ORIGINAL)
    colunas = list(original[0].keys())
    categorias = colunas[3:]
    assert len(original) == 53, len(original)
    dois_originais = {doi(r) for r in original}

    alteracoes = ler(ALTERACOES)
    sai = {doi(r) for r in alteracoes if r['acao'] == 'exclui'}
    entra = {doi(r) for r in alteracoes if r['acao'] == 'inclui'}
    assert sai <= dois_originais, sai - dois_originais
    assert not entra & dois_originais, entra & dois_originais

    inclusoes = ler(INCLUSOES)
    assert list(inclusoes[0].keys()) == colunas
    assert {doi(r) for r in inclusoes} == entra

    # Cada inclusão, codificada pelas regras do 03 a partir do resumo versionado.
    falhas = []
    resumos = {e['doi'].lower(): e for e in
               json.load(open(RESUMOS, encoding='utf-8'))['estudos']}
    assert set(resumos) == entra, set(resumos) ^ entra
    for r in inclusoes:
        e = resumos[doi(r)]
        pela_regra = codifica_pelas_regras(e['titulo_en'], e['abstract_en'])
        assert set(pela_regra) == set(categorias), set(pela_regra) ^ set(categorias)
        for c in categorias:
            if int(r[c]) != pela_regra[c]:
                falhas.append(f'{r["doi"]}, {c}: {r[c]} na tabela, {pela_regra[c]} pela regra do 03')
    print(f'{len(inclusoes)} inclusão(ões) conferida(s) pelas regras do 03')

    res = json.load(open(RESULTADOS, encoding='utf-8'))
    novo = [r for r in original if doi(r) not in sai] + inclusoes
    n = len(novo)
    assert n == res['fluxo']['incluidos'], n

    with open(SAIDA, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=colunas, lineterminator='\n')
        w.writeheader()
        w.writerows(novo)
    print(f'{n} estudos; sai {len(sai)}, entra {len(entra)}')
    print(f'gravado em {os.path.basename(SAIDA)}\n')

    # Percentuais contra o artigo. Com os outros 52 fixos, só um valor da
    # inclusão reproduz cada percentual impresso, e tem de ser o registrado.
    print(f'{"":<28}{"recalculado":>12}{"artigo":>8}')
    for c in categorias:
        k = sum(int(r[c]) for r in novo)
        pct = round(k / n * 100)
        alvo = PUBLICADO.get(c)
        marca = '' if alvo is None else ('ok' if pct == alvo else '<<<')
        print(f'  {c:<26}{k:>4} ({pct:>3}%){"" if alvo is None else f"{alvo:>6}%"}  {marca}')
        if alvo is None:
            continue
        if pct != alvo:
            falhas.append(f'{c}: {pct}% recalculado, {alvo}% no artigo')
        resto = k - sum(int(r[c]) for r in inclusoes)
        compativeis = [v for v in (0, 1) if round((resto + v) / n * 100) == alvo]
        registrado = [int(r[c]) for r in inclusoes]
        if len(inclusoes) == 1 and compativeis != registrado:
            falhas.append(f'{c}: valores compatíveis {compativeis}, registrado {registrado}')
    # LSTM é subconjunto da família recorrente nas regras do 03.
    for r in novo:
        assert int(r['LSTM (menção estrita)']) <= int(r['Recorrentes (LSTM/RNN/GRU)']), r['doi']

    anos = Counter(int(r['ano']) for r in novo)
    print('\nestudos por ano:', dict(sorted(anos.items())))
    if dict(anos) != ANOS_PUBLICADOS:
        falhas.append(f'anos {dict(sorted(anos.items()))} != {ANOS_PUBLICADOS}')
    recentes = sum(v for a, v in anos.items() if 2023 <= a <= 2025)
    if recentes != RECENTES_PUBLICADOS:
        falhas.append(f'{recentes} estudos de 2023 a 2025; o artigo diz {RECENTES_PUBLICADOS}')

    # Fluxo e amostras, contra os resultados registrados.
    fl = res['fluxo']
    assert fl['apos_escopo'] + fl['busca_suplementar'] == fl['avaliados_resumo_integral']
    excl = sum(fl['excluidos'].values())
    assert fl['avaliados_resumo_integral'] - excl == fl['incluidos'] == n
    busca = ler(BUSCA)
    assert len(busca) == fl['busca_suplementar'] == res['busca_suplementar']['registros']
    assert sum(r['situacao'] != 'incluído' for r in busca) == fl['excluidos']['busca_suplementar']
    assert {r['doi'].lower() for r in busca if r['situacao'] == 'incluído'} == entra
    li = res['leitura_integral']
    cega = res['segunda_codificacao_cega_70']
    li48 = res['leitura_integral_48']
    assert set(li['excluidos']) | set(cega['excluidos_do_conjunto']) | \
        set(li48['excluidos_do_conjunto']) == sai
    assert len(cega['excluidos_do_conjunto']) == fl['excluidos']['segunda_codificacao_cega']
    assert len(li48['excluidos_do_conjunto']) == fl['excluidos']['leitura_integral_48']
    assert set(li48['excluidos_do_conjunto']) == set(li48['inclusao_nao_confirmada'])
    etapas = Counter(r['etapa'] for r in alteracoes if r['acao'] == 'exclui')
    assert sorted(etapas.values()) == sorted([fl['excluidos']['leitura_integral_amostra'],
                                              fl['excluidos']['segunda_codificacao_cega'],
                                              fl['excluidos']['leitura_integral_48']]), etapas
    assert all(c['doi'] in dois_originais for c in li['casos']), 'caso fora dos 53 originais'
    triados = {r['doi'].strip().lower() for r in ler(TRIADOS)}
    assert len(triados) == 70
    sc = res['segunda_codificacao']
    assert all(d['doi'] in triados for d in sc['discordancias'])
    assert sc['amostra'] - sc['acordo'] == len(sc['discordancias'])
    print(f'fluxo: {fl["apos_escopo"]} + {fl["busca_suplementar"]} = '
          f'{fl["avaliados_resumo_integral"]} avaliados, {excl} excluídos, {n} incluídos')

    if falhas:
        print('\nNÃO CONFERE:')
        for f in falhas:
            print('  ' + f)
        return 1
    print('\nOK: os percentuais, os anos e o fluxo reproduzem o artigo do NDAE.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
