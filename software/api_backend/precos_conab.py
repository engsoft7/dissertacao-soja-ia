# -*- coding: utf-8 -*-
"""Preço da soja em grão recebido pelo produtor, média do mês no estado, da CONAB.

O workflow precos-conab.yml coleta todo dia os preços agropecuários que a CONAB
publica abertos e grava a soja dos cinco estados do produto em
pesquisa/dados/conab/precos_soja_mensal_uf.csv (ver
software/automacao_github/coleta_precos_conab.py). Este módulo só lê esse
arquivo: a API não depende do portal da CONAB estar no ar, e um mês novo chega
pelo merge automático da coleta, sem mexer no código.

Vai à tela Mercado do aplicativo e ao painel como referência oficial, ao lado
da cotação do dia da Agrolink: é preço de porteira, sem frete até o porto, e é
a média do mês. O mês vai sempre junto, para a tela não passar o número de um
mês passado por preço de hoje. O preço padrão da simulação continua o do
levantamento de custos (financas.py), que é da mesma praça do custo.
"""
from __future__ import annotations

import csv
import threading
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parents[2] / "pesquisa" / "dados" / "conab" / "precos_soja_mensal_uf.csv"
FONTE = "CONAB, preço da soja em grão recebido pelo produtor, média do mês no estado"
FONTE_REGIONAL = "CONAB, preço semanal regional da soja em grão recebido pelo produtor, por região geográfica imediata"
ARQUIVO_REGIONAL = ARQUIVO.with_name("precos_soja_semanal_regiao_imediata.csv")
# O link mostrado com o preço é a página de preços da CONAB no gov.br, a mesma
# da tela Sobre do aplicativo (FontesOficiais.kt). A coleta continua baixando os
# arquivos do portal de informações (coleta_precos_conab.py), que está, desde
# dezembro de 2026, com certificado HTTPS de outro nome.
URL = "https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/precos-agropecuarios"
PRECO_MIN, PRECO_MAX = 40.0, 400.0

_cache: dict = {}
_trava = threading.Lock()


def _linhas(arquivo: Path) -> list[dict]:
    """O CSV inteiro, relido só quando o arquivo muda (o merge da coleta troca o arquivo no servidor)."""
    try:
        marca = arquivo.stat().st_mtime_ns
    except OSError:
        return []
    with _trava:
        if _cache.get("chave") == (str(arquivo), marca):
            return _cache["linhas"]
    try:
        with arquivo.open(encoding="utf-8", newline="") as f:
            linhas = list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        print(f"[precos_conab] {arquivo}: {type(e).__name__}: {e}", flush=True)
        return []
    with _trava:
        _cache.update(chave=(str(arquivo), marca), linhas=linhas)
    return linhas


def mensal(uf: str, arquivo: Path | None = None) -> dict | None:
    """O mês mais recente da CONAB no estado, ou None quando não há.

    {"uf": "PA", "mes": "2026-10", "preco_saca": 133.8, "fonte": ..., "url": ...}
    """
    meses = []
    for l in _linhas(arquivo or ARQUIVO):
        if l.get("uf") != uf:
            continue
        try:
            ano, mes, preco = int(l["ano"]), int(l["mes"]), float(l["preco_saca"])
        except (KeyError, TypeError, ValueError):
            continue
        if 1 <= mes <= 12 and PRECO_MIN <= preco <= PRECO_MAX:
            meses.append((ano, mes, preco))
    if not meses:
        return None
    ano, mes, preco = max(meses)
    return {"uf": uf, "mes": f"{ano:04d}-{mes:02d}", "preco_saca": round(preco, 2), "fonte": FONTE, "url": URL}



# A semana anterior só conta para a variação quando é a semana de antes mesmo
# (ou a de antes dela, se a CONAB pulou um feriado): comparar com um preço de
# meses atrás chamaria de "variação na semana" o que não é.
MAX_DIAS_SEMANA_ANTERIOR = 14


def semanal_regional(uf: str, arquivo: Path | None = None) -> list[dict]:
    """Última cotação semanal disponível em cada região imediata do estado.

    O código IBGE de seis dígitos é regional, não municipal. O resultado nunca
    deve ser apresentado como cotação específica de um município.

    Cada região traz também a semana anterior, quando ela existe e começa até
    MAX_DIAS_SEMANA_ANTERIOR dias antes da última: "preco_anterior_saca",
    "inicio_anterior" e "variacao_saca" (última menos anterior, em R$/saca).
    Sem semana anterior próxima, os três vêm nulos.
    """
    from datetime import date

    semanas: dict[str, dict[str, dict]] = {}
    for linha in _linhas(arquivo or ARQUIVO_REGIONAL):
        if (linha.get("uf") or "").strip().upper() != uf.upper():
            continue
        codigo = (linha.get("cod_ibge_regiao") or "").strip()
        nome = (linha.get("regiao_imediata") or "").strip()
        try:
            inicio = linha["inicio"]
            fim = linha["fim"]
            preco = float(linha["preco_saca"])
            date.fromisoformat(inicio)
            date.fromisoformat(fim)
        except (KeyError, TypeError, ValueError):
            continue
        if len(codigo) != 6 or not codigo.isdigit() or not nome or not PRECO_MIN <= preco <= PRECO_MAX:
            continue
        semanas.setdefault(codigo, {})[inicio] = {
            "uf": uf.upper(), "cod_ibge_regiao": codigo, "regiao_imediata": nome,
            "inicio": inicio, "fim": fim, "preco_saca": round(preco, 2),
            "fonte": FONTE_REGIONAL, "url": URL,
        }
    saida = []
    for por_inicio in semanas.values():
        datas = sorted(por_inicio)
        ultima = dict(por_inicio[datas[-1]])
        ultima.update(preco_anterior_saca=None, inicio_anterior=None, variacao_saca=None)
        if len(datas) > 1:
            anterior = por_inicio[datas[-2]]
            dias = (date.fromisoformat(ultima["inicio"]) - date.fromisoformat(anterior["inicio"])).days
            if 0 < dias <= MAX_DIAS_SEMANA_ANTERIOR:
                ultima.update(preco_anterior_saca=anterior["preco_saca"], inicio_anterior=anterior["inicio"],
                              variacao_saca=round(ultima["preco_saca"] - anterior["preco_saca"], 2))
        saida.append(ultima)
    return sorted(saida, key=lambda x: (x["regiao_imediata"], x["cod_ibge_regiao"]))
