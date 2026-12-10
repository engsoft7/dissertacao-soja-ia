"""Confere o fluxograma PRISMA da revisão com os arquivos da busca de 9 de julho de 2026.

Os quatro arquivos desta pasta vieram do Google Drive do autor, gravados no dia da busca:
  - Triagem_2026-07-09.ipynb: o notebook executado no Colab, com a saída original;
  - prisma_numeros.json: os totais gravados pelo notebook;
  - triagem_rsl.csv: os 1.182 registros que passaram na triagem automática;
  - triagem_refinada.csv: os 70 estudos que seguiram para a leitura do resumo.

O script confere:
  1. a aritmética do fluxograma e a saída impressa pelo notebook;
  2. que a regra de escopo descrita abaixo leva dos 1.182 aos mesmos 70 estudos de
     triagem_refinada.csv e de ../estudos_triados.csv, com a mesma prioridade;
  3. que os números conferem com os do artigo enviado ao NDAE.

A regra de escopo foi reconstruída em 10/12/2026 a partir dos arquivos: o código que gerou
triagem_refinada.csv não foi guardado. Ela reproduz os 70 estudos sem sobra nem falta.

Uso: python confere_busca.py   (sai com código 1 se algo não conferir)
"""
import csv
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10_000_000)

# Números do artigo enviado ao NDAE (seção 3, primeiro parágrafo, e Figura 1)
ARTIGO = {
    "identificacao": 4000,
    "duplicatas_removidas": 1278,
    "triados": 2722,
    "excluidos_triagem": 1540,
    "elegiveis_leitura_integral": 1182,
    "triados_por_escopo": 70,
}

# Regra de escopo (título e resumo em minúsculas)
SOJA = re.compile(r"soy")
RENDIMENTO_TITULO = re.compile(r"yield")
PREVISAO_TITULO = re.compile(r"predict|forecast|estimat")
TECNICA_TITULO = re.compile(
    r"machine learning|deep learning|neural|random forest|xgboost|lstm|cnn"
    r"|artificial intelligence|support vector|boost"
)

erros = []


def confere(cond, msg):
    print(("OK   " if cond else "ERRO ") + msg)
    if not cond:
        erros.append(msg)


def ler_csv(nome):
    with open(os.path.join(AQUI, nome), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# 1. Totais gravados e saída do notebook ------------------------------------
p = json.load(open(os.path.join(AQUI, "prisma_numeros.json"), encoding="utf-8"))
confere(p["data_da_busca"] == "2026-07-09", f"data da busca {p['data_da_busca']}")
confere(p["identificacao"] - p["duplicatas_removidas"] == p["triados"],
        f"{p['identificacao']} identificados - {p['duplicatas_removidas']} duplicatas = {p['triados']} triados")
confere(p["triados"] - p["excluidos_triagem"] == p["elegiveis_leitura_integral"],
        f"{p['triados']} triados - {p['excluidos_triagem']} excluídos = {p['elegiveis_leitura_integral']} elegíveis")
confere(sum(p["por_base"].values()) == p["triados"] and set(p["por_base"]) == {"OpenAlex", "Crossref"},
        f"triados por base: {p['por_base']} (nenhum do Semantic Scholar)")

nb = json.load(open(os.path.join(AQUI, "Triagem_2026-07-09.ipynb"), encoding="utf-8"))
saida = "".join("".join(o.get("text", [])) for o in nb["cells"][0]["outputs"])
blocos = re.split(r"=== (OpenAlex|Crossref|Semantic Scholar) ===", saida)
por_consulta = {blocos[i]: [int(n) for n in re.findall(r"-> (\d+)", blocos[i + 1])]
                for i in range(1, len(blocos), 2)}
confere(por_consulta == {"OpenAlex": [600] * 4, "Crossref": [400] * 4, "Semantic Scholar": [0] * 4},
        f"registros por consulta na saída do notebook: {por_consulta}")
m = re.search(r"sem resumo: (\d+) \| fora do escopo: (\d+)", saida)
confere(m and int(m.group(1)) + int(m.group(2)) == p["excluidos_triagem"],
        f"excluídos na triagem automática: {m.group(1)} sem resumo + {m.group(2)} fora do escopo")
for chave in ("identificacao", "duplicatas_removidas", "triados", "excluidos_triagem", "elegiveis_leitura_integral"):
    confere(re.search(rf"{chave}: {p[chave]}\b", saida) is not None, f"saída do notebook imprime {chave} = {p[chave]}")

# 2. Dos 1.182 aos 70 --------------------------------------------------------
elegiveis = ler_csv("triagem_rsl.csv")
confere(len(elegiveis) == p["elegiveis_leitura_integral"], f"triagem_rsl.csv tem {len(elegiveis)} registros")

selecionados = {}
for r in elegiveis:
    titulo = (r["titulo"] or "").lower()
    resumo = (r["abstract"] or "").lower()
    if not (SOJA.search(titulo) or SOJA.search(resumo)):
        continue
    if RENDIMENTO_TITULO.search(titulo) and PREVISAO_TITULO.search(titulo) and TECNICA_TITULO.search(titulo):
        selecionados[r["doi"].strip().lower()] = ("ALTA" if SOJA.search(titulo) else "MEDIA", r["base"])

refinada = {r["doi"].strip().lower(): r["PRIORIDADE"] for r in ler_csv("triagem_refinada.csv")}
triados = {r["doi"].strip().lower() for r in ler_csv(os.path.join("..", "estudos_triados.csv"))}
confere(set(selecionados) == set(refinada),
        f"a regra seleciona {len(selecionados)} estudos; triagem_refinada.csv tem {len(refinada)} "
        f"(sobram {len(set(selecionados) - set(refinada))}, faltam {len(set(refinada) - set(selecionados))})")
confere(all(selecionados[d][0] == refinada[d] for d in refinada if d in selecionados),
        "prioridade ALTA (soja no título) e MEDIA (soja só no resumo) conferem")
confere({b for _, b in selecionados.values()} == {"OpenAlex"}, "os 70 vêm todos do OpenAlex")
confere(set(refinada) == triados, "os 70 de triagem_refinada.csv são os 70 de ../estudos_triados.csv")

# 3. Artigo ---------------------------------------------------------------------
calculado = {k: p[k] for k in ARTIGO if k in p}
calculado["triados_por_escopo"] = len(selecionados)
for k, v in ARTIGO.items():
    confere(calculado[k] == v, f"artigo: {k} = {v}")

if erros:
    print(f"\n{len(erros)} item(ns) não conferem.")
    sys.exit(1)
print("\nOK: o fluxograma do artigo confere com os arquivos da busca de 9 de julho de 2026.")
