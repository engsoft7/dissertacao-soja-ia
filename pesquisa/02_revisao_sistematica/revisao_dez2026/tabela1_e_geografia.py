# -*- coding: utf-8 -*-
"""
Tabela 1, Figura 3 e cobertura geográfica do artigo do NDAE (revisão sistemática).

- R² do melhor modelo (Figura 3) e R² por desenho de validação (Tabela 1): lidos
  de r2_melhor_modelo.csv, uma linha por estudo, com o trecho do resumo (ou do
  texto completo) de onde vem o valor e o desenho que o resumo informa.
- Cobertura geográfica: país de cada um dos 44 estudos, da coluna `pais` de
  leitura_integral_48.csv (leitura do texto completo).

Confere que os 15 estudos estão entre os 44 do conjunto, que o desenho e o
país usam os valores previstos, e compara as medidas com o bloco
tabela1_e_geografia de resultados.json. Sai com erro se algo não conferir.

Uso:  python tabela1_e_geografia.py            # confere
      python tabela1_e_geografia.py --gravar   # grava o bloco em resultados.json
"""
import csv
import json
import os
import statistics
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.join(AQUI, 'r2_melhor_modelo.csv')
LEITURA = os.path.join(AQUI, 'leitura_integral_48.csv')
CONJUNTO = os.path.join(AQUI, 'codificacao_dez2026.csv')
RESULTADOS = os.path.join(AQUI, 'resultados.json')

DESENHOS = ['não informado', 'conjunto de teste', 'validação cruzada', 'anos não vistos',
            'transferência entre regiões']
FONTES = {'resumo', 'texto completo'}
EUA = {'EUA', 'Estados Unidos'}
# Região de cada estudo só do Brasil, conferida no título, no resumo e nas notas
# da leitura integral (ver README.md).
REGIAO_BRASIL = {'E02': 'Paraná', 'E03': 'Goiás', 'E10': 'MATOPIBA', 'E14': 'MATOPIBA',
                 'E21': 'Paraná', 'E39': 'Paraná'}


def ler(caminho):
    with open(caminho, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def resumo_de(valores):
    v = sorted(valores)
    return {'n': len(v), 'min': v[0], 'max': v[-1], 'mediana': round(statistics.median(v), 4)}


def medir():
    falhas = []
    r2 = ler(R2)
    leitura = {r['codigo']: r for r in ler(LEITURA)}
    conjunto = {r['doi'].lower() for r in ler(CONJUNTO)}
    if len(conjunto) != 44:
        falhas.append(f'o conjunto tem {len(conjunto)} estudos, não 44')

    for r in r2:
        c = r['codigo']
        if c not in leitura or leitura[c]['doi'].lower() != r['doi'].lower():
            falhas.append(f'{c}: código e DOI não batem com leitura_integral_48.csv')
        if r['doi'].lower() not in conjunto:
            falhas.append(f'{c}: fora dos 44 estudos do conjunto')
        if r['desenho_tabela1'] not in DESENHOS:
            falhas.append(f'{c}: desenho {r["desenho_tabela1"]!r} fora da lista')
        if r['fonte_r2'] not in FONTES or r['fonte_desenho'] not in FONTES:
            falhas.append(f'{c}: fonte fora da lista')
        if round(float(r['r2']), 2) != float(r['r2_na_figura']):
            falhas.append(f'{c}: r2_na_figura não é o R² arredondado')
    if len({r['codigo'] for r in r2}) != len(r2):
        falhas.append('estudo repetido em r2_melhor_modelo.csv')

    valores = [float(r['r2']) for r in r2]
    tabela1 = {d: resumo_de([float(r['r2']) for r in r2 if r['desenho_tabela1'] == d])
               for d in DESENHOS}
    figura3 = resumo_de(valores)
    figura3['do_resumo'] = sum(r['fonte_r2'] == 'resumo' for r in r2)
    figura3['do_texto_completo'] = [r['codigo'] for r in r2 if r['fonte_r2'] == 'texto completo']
    desenho_do_texto = [r['codigo'] for r in r2 if r['fonte_desenho'] == 'texto completo']

    incluidos = [r for r in leitura.values() if r['inclusao_confirmada'] == 'S']
    if {r['doi'].lower() for r in incluidos} != conjunto:
        falhas.append('os incluídos da leitura integral não são os 44 do conjunto')
    so_eua, so_brasil, eua_e_outro, outros = [], [], [], []
    for r in sorted(incluidos, key=lambda x: x['codigo']):
        partes = {p.strip() for p in r['pais'].split(';')}
        if partes <= EUA:
            so_eua.append(r['codigo'])
        elif partes == {'Brasil'}:
            so_brasil.append(r['codigo'])
        elif partes & EUA:
            eua_e_outro.append(r['codigo'] + ': ' + r['pais'])
        else:
            outros.append(r['codigo'] + ': ' + r['pais'])
    if set(so_brasil) != set(REGIAO_BRASIL):
        falhas.append(f'estudos só do Brasil {so_brasil} diferentes de REGIAO_BRASIL')
    geografia = {
        'fonte': 'coluna pais de leitura_integral_48.csv (texto completo), 44 incluídos',
        'so_eua': len(so_eua),
        'so_brasil': len(so_brasil),
        'eua_com_outro_pais': eua_e_outro,
        'outros': outros,
        'regiao_dos_estudos_so_do_brasil': {c: REGIAO_BRASIL[c] for c in so_brasil},
        'com_o_brasil_entre_os_paises': len(so_brasil) + sum(
            'Brasil' in x for x in eua_e_outro + outros),
    }
    medidas = {
        'tabela1': tabela1,
        'figura3': figura3,
        'desenho_lido_no_texto_completo': desenho_do_texto,
        'geografia': geografia,
    }
    return medidas, falhas


def main():
    medidas, falhas = medir()
    print(json.dumps(medidas, ensure_ascii=False, indent=1))
    with open(RESULTADOS, encoding='utf-8') as f:
        res = json.load(f)
    if '--gravar' in sys.argv and 'tabela1_e_geografia' not in res:
        # Acrescenta o bloco no fim do arquivo sem reformatar o que já está lá.
        bloco = dict({'quando': '10 de dezembro de 2026', 'tabela_r2': 'r2_melhor_modelo.csv',
                      'script': 'tabela1_e_geografia.py'}, **medidas)
        with open(RESULTADOS, encoding='utf-8') as f:
            texto = f.read().rstrip()
        corpo = json.dumps(bloco, ensure_ascii=False, indent=2).replace('\n', '\n  ')
        texto = texto[:-1].rstrip() + ',\n  "tabela1_e_geografia": ' + corpo + '\n}\n'
        with open(RESULTADOS, 'w', encoding='utf-8') as f:
            f.write(texto)
        res = json.loads(texto)
        print('\nbloco tabela1_e_geografia gravado em resultados.json')
    bloco = res.get('tabela1_e_geografia')
    if bloco is None:
        falhas.append('resultados.json ainda não tem o bloco tabela1_e_geografia')
    else:
        falhas += [f'{k}: calculado {v!r}, resultados.json diz {bloco.get(k)!r}'
                   for k, v in medidas.items() if bloco.get(k) != v]
    if falhas:
        print('\nNÃO CONFERE:\n- ' + '\n- '.join(falhas))
        sys.exit(1)
    print('\nOK: Tabela 1, Figura 3 e geografia conferem com resultados.json.')


if __name__ == '__main__':
    main()
