# -*- coding: utf-8 -*-
"""
Medidas da leitura integral dos 48 estudos do conjunto do artigo do NDAE, feita
em 6/12/2026 (ver leitura_integral_protocolo.md).

Confere que leitura_integral_48.csv cobre os 48 de lista_textos_completos.csv,
que cada campo tem um valor permitido pelo protocolo, calcula as medidas sobre
os estudos com texto obtido e compara com o bloco leitura_integral_48 de
resultados.json. Sai com erro se algo não conferir.

Uso:  python leitura_integral_48.py
"""
import csv
import json
import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
LISTA = os.path.join(AQUI, 'lista_textos_completos.csv')
LEITURA = os.path.join(AQUI, 'leitura_integral_48.csv')
RESULTADOS = os.path.join(AQUI, 'resultados.json')

CAMPOS = ['codigo', 'doi', 'texto_obtido', 'inclusao_confirmada', 'motivo_exclusao',
          'tecnica_resumo', 'tecnica_texto', 'tecnica_coincide', 'r2_resumo', 'r2_texto',
          'r2_onde', 'r2_resumo_confere', 'validacao_desenho', 'validacao_onde', 'escala',
          'pais', 'problema_r2', 'localizacao', 'observacao']
CATEGORIAS = {'Recorrentes', 'CNN', 'Transformer', 'Random Forest', 'SVR/SVM', 'XGBoost',
              'Regressão linear', 'MLP'}
DESENHOS = {'ano ou safra deixado de fora', 'divisão temporal', 'validação cruzada aleatória',
            'divisão aleatória treino e teste', 'divisão espacial', 'não descrito'}
ONDE = {'resumo', 'so_texto_completo', 'nenhum'}
ESCALAS = {'talhão', 'município ou condado', 'estado ou região', 'país'}


def ler(caminho):
    with open(caminho, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def tecnica_valida(valor, aceita_sem_indicacao=False):
    if aceita_sem_indicacao and valor == 'resumo não indica':
        return True
    partes = valor.split('+')
    return all(p in CATEGORIAS or (p.startswith('outra: ') and len(p) > 7) for p in partes)


def conferir(linhas, lista):
    erros = []
    if [c for c in CAMPOS] != list(linhas[0].keys()):
        erros.append(f'colunas: {list(linhas[0].keys())}')
    esperados = {r['codigo']: r['doi'].lower() for r in lista}
    obtidos = {r['codigo']: r['doi'].lower() for r in linhas}
    if len(linhas) != 48 or obtidos != esperados:
        erros.append('a planilha não cobre exatamente os 48 de lista_textos_completos.csv')
    for r in linhas:
        c = r['codigo']
        if r['texto_obtido'] not in ('S', 'N'):
            erros.append(f'{c}: texto_obtido {r["texto_obtido"]!r}')
        if r['texto_obtido'] == 'N':
            continue
        if r['inclusao_confirmada'] not in ('S', 'N'):
            erros.append(f'{c}: inclusao_confirmada {r["inclusao_confirmada"]!r}')
        if (r['inclusao_confirmada'] == 'N') != bool(r['motivo_exclusao'].strip()):
            erros.append(f'{c}: motivo_exclusao não acompanha inclusao_confirmada')
        if not tecnica_valida(r['tecnica_resumo'], aceita_sem_indicacao=True):
            erros.append(f'{c}: tecnica_resumo {r["tecnica_resumo"]!r}')
        if not tecnica_valida(r['tecnica_texto']):
            erros.append(f'{c}: tecnica_texto {r["tecnica_texto"]!r}')
        esperado = ('NA' if r['tecnica_resumo'] == 'resumo não indica'
                    else 'S' if r['tecnica_resumo'] == r['tecnica_texto'] else 'N')
        if r['tecnica_coincide'] != esperado:
            erros.append(f'{c}: tecnica_coincide {r["tecnica_coincide"]!r}, esperado {esperado}')
        if r['r2_onde'] not in ONDE:
            erros.append(f'{c}: r2_onde {r["r2_onde"]!r}')
        if (r['r2_onde'] == 'resumo') != bool(r['r2_resumo'].strip()):
            erros.append(f'{c}: r2_resumo não acompanha r2_onde')
        # o R² do resumo pode não aparecer no texto completo (r2_resumo_confere = N)
        if (r['r2_onde'] == 'nenhum' and r['r2_texto'].strip()) or \
           (r['r2_onde'] == 'so_texto_completo' and not r['r2_texto'].strip()) or \
           (r['r2_onde'] == 'resumo' and not r['r2_texto'].strip()
            and r['r2_resumo_confere'] != 'N'):
            erros.append(f'{c}: r2_texto não acompanha r2_onde')
        conf = r['r2_resumo_confere']
        if (r['r2_onde'] == 'resumo' and conf not in ('S', 'N')) or \
           (r['r2_onde'] != 'resumo' and conf != 'NA'):
            erros.append(f'{c}: r2_resumo_confere {conf!r} com r2_onde {r["r2_onde"]!r}')
        if r['validacao_desenho'] not in DESENHOS:
            erros.append(f'{c}: validacao_desenho {r["validacao_desenho"]!r}')
        if r['validacao_onde'] not in ONDE:
            erros.append(f'{c}: validacao_onde {r["validacao_onde"]!r}')
        if (r['validacao_onde'] == 'nenhum') != (r['validacao_desenho'] == 'não descrito'):
            erros.append(f'{c}: validacao_onde não acompanha validacao_desenho')
        if r['escala'] not in ESCALAS:
            erros.append(f'{c}: escala {r["escala"]!r}')
    return erros


def medidas(linhas):
    lidos = [r for r in linhas if r['texto_obtido'] == 'S']
    com_tecnica = [r for r in lidos if r['tecnica_coincide'] != 'NA']
    r2_resumo = [r for r in lidos if r['r2_onde'] == 'resumo']
    onde_r2 = Counter(r['r2_onde'] for r in lidos)
    onde_val = Counter(r['validacao_onde'] for r in lidos)
    return {
        'lidos': len(lidos),
        'texto_nao_obtido': sorted(r['doi'] for r in linhas if r['texto_obtido'] == 'N'),
        'inclusao_nao_confirmada': sorted(r['doi'] for r in lidos
                                          if r['inclusao_confirmada'] == 'N'),
        'resumo_indica_tecnica': len(com_tecnica),
        'tecnica_principal_coincide': sum(r['tecnica_coincide'] == 'S' for r in com_tecnica),
        'r2_no_resumo': len(r2_resumo),
        'r2_do_resumo_confirmados': sum(r['r2_resumo_confere'] == 'S' for r in r2_resumo),
        'r2_so_no_texto_completo': onde_r2['so_texto_completo'],
        'r2_em_lugar_nenhum': onde_r2['nenhum'],
        'validacao_no_resumo': onde_val['resumo'],
        'validacao_so_no_texto_completo': onde_val['so_texto_completo'],
        'validacao_em_lugar_nenhum': onde_val['nenhum'],
        'desenho_de_validacao': dict(sorted(Counter(r['validacao_desenho'] for r in lidos).items(),
                                            key=lambda kv: (-kv[1], kv[0]))),
        'escala': dict(sorted(Counter(r['escala'] for r in lidos).items(),
                              key=lambda kv: (-kv[1], kv[0]))),
        'com_problema_no_r2': sum(bool(r['problema_r2'].strip()) for r in lidos),
    }


def main():
    lista = ler(LISTA)
    linhas = ler(LEITURA)
    erros = conferir(linhas, lista)
    if erros:
        print('PLANILHA COM ERROS:\n  ' + '\n  '.join(erros))
        return 1

    m = medidas(linhas)
    n = m['lidos']
    print(f"textos lidos: {n} de 48")
    print(f"inclusão não confirmada: {len(m['inclusao_nao_confirmada'])} "
          f"{m['inclusao_nao_confirmada']}")
    print(f"técnica principal do resumo igual à do texto completo: "
          f"{m['tecnica_principal_coincide']} de {m['resumo_indica_tecnica']} "
          f"(o resumo não indica em {n - m['resumo_indica_tecnica']})")
    print(f"R² no resumo: {m['r2_no_resumo']}, confirmado no texto completo em "
          f"{m['r2_do_resumo_confirmados']}")
    print(f"R² só no texto completo: {m['r2_so_no_texto_completo']}; "
          f"em lugar nenhum: {m['r2_em_lugar_nenhum']}")
    print(f"validação no resumo: {m['validacao_no_resumo']}; só no texto completo: "
          f"{m['validacao_so_no_texto_completo']}; em lugar nenhum: "
          f"{m['validacao_em_lugar_nenhum']}")
    print('desenho de validação:', m['desenho_de_validacao'])
    print('escala:', m['escala'])
    print(f"estudos com problema no R²: {m['com_problema_no_r2']}")

    res = json.load(open(RESULTADOS, encoding='utf-8')).get('leitura_integral_48')
    if res is None:
        print('\nresultados.json ainda não tem o bloco leitura_integral_48.')
        return 1
    falhas = [f'{k}: calculado {v!r}, resultados.json diz {res.get(k)!r}'
              for k, v in m.items() if res.get(k) != v]
    if falhas:
        print('\nNÃO CONFERE:\n  ' + '\n  '.join(falhas))
        return 1
    print('\nOK: as medidas conferem com resultados.json.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
