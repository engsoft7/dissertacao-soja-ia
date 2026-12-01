# -*- coding: utf-8 -*-
"""
Painel de Inteligência e Previsão de Safra de Soja — Pará

Execução:
    streamlit run app.py
"""
import importlib
import model as M
# O Streamlit Cloud, ao receber um push, roda o app.py novo e mantém na
# memória o model.py de antes: o painel caiu com KeyError em 07/11/2026,
# quando o app.py novo pediu um campo que o model.py velho não devolvia.
# Sem a marca da versão atual, o módulo é recarregado.
if getattr(M, "VERSAO_DO_MODULO", 0) < 3:
    M = importlib.reload(M)
import json
import math
import re
from html import escape as escapa_html
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import altair as alt  # type: ignore  # pyrefly: ignore[missing-import]
import branca.colormap as cm  # type: ignore  # pyrefly: ignore[missing-import]
import folium  # type: ignore  # pyrefly: ignore[missing-import]
import pandas as pd  # type: ignore  # pyrefly: ignore[missing-import]
import requests  # type: ignore  # pyrefly: ignore[missing-import]
import streamlit as st  # type: ignore  # pyrefly: ignore[missing-import]
import streamlit.components.v1 as components
# type: ignore  # pyrefly: ignore[missing-import]
# type: ignore  # pyrefly: ignore[missing-import]
from streamlit_folium import st_folium  # type: ignore  # pyrefly: ignore[missing-import]
from streamlit_theme import st_theme  # type: ignore

sys.path.insert(0, str(Path(__file__).resolve().parent))

DADOS = Path(__file__).resolve().parents[2] / \
    "pesquisa" / "dados" / "soja_para_painel.csv"
DATA_ATUALIZACAO = DADOS.parent / "ultima_atualizacao.txt"
METRICAS_SALVAS = DADOS.parent / "metricas_validacao.json"
MUNICIPIOS = DADOS.parent / "municipios_para.csv"
GEO_PARA = DADOS.parent / "para_geo.json"
RIOS_PARA = DADOS.parent / "rios_para.json"
EVENTOS_ENSO = DADOS.parent / "eventos_enso.json"
SACA_KG = 60  # saca de soja

# ── LEVANTAMENTO DA CONAB (preço, custo, praça e data) ───────────────────────
# Vem de pesquisa/dados/conab/levantamento_atual.json, o MESMO arquivo que a
# API lê, gerado dos CSVs da extração por
# software/automacao_github/gera_levantamento_conab.py e atualizado pelo
# workflow mensal. Painel, API e aplicativo passam a não poder discordar sobre
# qual levantamento está em uso, e as legendas acompanham a CONAB sozinhas:
# antes a praça e a data estavam escritas por extenso em cada legenda, e
# envelheciam em silêncio.
#
# Lê o arquivo direto, sem importar financas.py, de propósito: o painel tem que
# abrir mesmo quando aquele módulo não importa (foi o que o derrubou em
# 30/08/2026), e um dado de arquivo não deve depender de um import opcional.
LEVANTAMENTO_JSON = DADOS.parent / "conab" / "levantamento_atual.json"

# Reserva de emergência, com o levantamento de março de 2026, para o painel
# abrir com números corretos se o arquivo faltar no deploy. Não é segunda fonte
# da verdade: test_robustez_painel.py confere que continua igual ao JSON.
# reserva-conab-inicio (reescrita por gera_levantamento_conab.py)
LEVANTAMENTO_CONAB_RESERVA = {
    "praca": "Pedro Afonso (TO)",
    "levantamento": "MAR-2026",
    "levantamento_extenso": "março de 2026",
    "preco_recebido_saca": 105.09,
    "custo_operacional_saca": 109.94,
    "custo_variavel_saca": 85.03,
    "custo_fixo_saca": 24.91,
    "produtividade_referencia_kg_ha": 2880.0,
    "produtividade_referencia_sc_ha": 48.0,
    "custo_operacional_ha": 5277.12,
    "custo_total_ha": 5714.88,
    "renda_fatores_ha": 437.76,
    "custo_por_componente": {
        "area_ha": 5042.88,
        "transporte_saca": 3.3,
        "taxa_receita": 0.015,
        "fonte": "custo_itens_pedro_afonso_to.csv"
    },
    "serie": {
        "levantamentos": 13,
        "periodo": "março de 2023 a março de 2026",
        "periodo_curto": "mar/2023 a mar/2026",
        "menor_saca": 105.09,
        "menor_levantamento": "MAR-2026",
        "menor_levantamento_extenso": "março de 2026",
        "maior_saca": 146.35,
        "maior_levantamento": "MAR-2023",
        "maior_levantamento_extenso": "março de 2023",
        "mediana_saca": 116.91,
        "media_saca": 118.89,
        "posicao_do_atual": 1,
        "levantamentos_negativos": [
            "MAI-2023",
            "MAR-2026"
        ]
    },
    "textos": {
        "descricao": "CONAB, Pedro Afonso (TO), março de 2026",
        "nota_preco": "R$ 105,09/sc é o menor dos 13 levantamentos da praça (mar/2023 a mar/2026, mediana R$ 116,91). Cenário conservador, não previsão de preço.",
        "nota_custo": "Custo operacional de R$ 109,94/sc, convertido para R$ 5.277,12/ha pela produtividade de referência do próprio levantamento (2.880 kg/ha, 48 sc/ha)."
    }
}
# reserva-conab-fim


def _carregar_levantamento_conab() -> dict:
    """Levantamento em vigor, com a reserva como rede de segurança.

    Nunca levanta exceção: é lido na importação do módulo, e um JSON ausente ou
    corrompido não pode impedir o painel de abrir.
    """
    try:
        dados = json.loads(LEVANTAMENTO_JSON.read_text(encoding="utf-8"))
        faltando = [c for c in LEVANTAMENTO_CONAB_RESERVA if c not in dados]
        faltando += [f"serie.{c}" for c in LEVANTAMENTO_CONAB_RESERVA["serie"]
                     if c not in dados.get("serie", {})]
        if faltando:
            raise KeyError(", ".join(faltando))
        return dados
    except Exception as e:  # noqa: BLE001 — abrir o painel vale mais
        print(f"[painel] levantamento da CONAB indisponivel "
              f"({type(e).__name__}: {e}); usando a reserva", flush=True)
        return LEVANTAMENTO_CONAB_RESERVA


LEVANTAMENTO_CONAB = _carregar_levantamento_conab()

# Nomes mantidos por serem usados em todo o arquivo; o valor agora é derivado.
CUSTO_OPERACIONAL_PADRAO_HA = LEVANTAMENTO_CONAB["custo_operacional_ha"]
CUSTO_TOTAL_PADRAO_HA = LEVANTAMENTO_CONAB["custo_total_ha"]
PRECO_RECEBIDO_CONAB_PADRAO_SACA = LEVANTAMENTO_CONAB["preco_recebido_saca"]
# Produtividade de referência do levantamento, base da conversão do custo por
# saca para custo por hectare. O custo por hectare está preso a ela.
PRODUTIVIDADE_REFERENCIA_CONAB_SC = LEVANTAMENTO_CONAB["produtividade_referencia_sc_ha"]
# Preço e custo operacional POR SACA na praça de referência, para a interface
# poder mostrar o resultado que o próprio levantamento apurou.
PRECO_RECEBIDO_CONAB_SACA_REF = LEVANTAMENTO_CONAB["preco_recebido_saca"]
CUSTO_OPERACIONAL_CONAB_SACA_REF = LEVANTAMENTO_CONAB["custo_operacional_saca"]
# Rótulo pronto para as legendas: "Pedro Afonso (TO), levantamento de março de
# 2026".
PRACA_CONAB = LEVANTAMENTO_CONAB["praca"]
LEVANTAMENTO_CONAB_EXTENSO = LEVANTAMENTO_CONAB["levantamento_extenso"]

# ── IDADE DO LEVANTAMENTO ────────────────────────────────────────────────────
# Sem isto, um painel aberto daqui a dois anos exibiria o preço de março de
# 2026 como se fosse o de hoje: o levantamento é um arquivo estático, e a
# automação depende de alguém manter o repositório. A idade é calculada a cada
# carregamento da página, nunca gravada, e por isso o produto se denuncia
# sozinho, sem rede e sem manutenção.
#
# Espelha financas.aviso_de_defasagem, porque o painel não pode depender de
# importar aquele módulo — foi um import quebrado que o derrubou em 30/08/2026.
# test_robustez_painel.py confere que os dois dizem exatamente a mesma frase.
MESES_SIGLA_CONAB = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6,
                     "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11,
                     "DEZ": 12}
MESES_PARA_AVISAR_CONAB = 5
MESES_PARA_ALERTAR_CONAB = 12


def meses_desde_o_levantamento(hoje: date | None = None, levantamento: dict | None = None) -> int | None:
    """Meses entre o levantamento selecionado e hoje; por padrão, o do Pará."""
    lev = levantamento or LEVANTAMENTO_CONAB
    rotulo = str(lev.get("levantamento", ""))
    sigla, _, ano = rotulo.partition("-")
    if sigla.upper() not in MESES_SIGLA_CONAB or not ano.isdigit():
        return None
    hoje = hoje or date.today()
    return (hoje.year - int(ano)) * 12 + (hoje.month - MESES_SIGLA_CONAB[sigla.upper()])


def aviso_de_defasagem(hoje: date | None = None, levantamento: dict | None = None) -> str | None:
    """Aviso de idade do levantamento selecionado; por padrão, o do Pará."""
    lev = levantamento or LEVANTAMENTO_CONAB
    meses = meses_desde_o_levantamento(hoje, lev)
    if meses is None or meses < MESES_PARA_AVISAR_CONAB:
        return None
    quando = lev.get("levantamento_extenso", "data desconhecida")
    if meses < MESES_PARA_ALERTAR_CONAB:
        return (f"Este levantamento é de {quando}, há {meses} meses. A CONAB "
                f"não publica em cadência fixa — confira no portal se há um "
                f"mais recente antes de decidir por este preço.")
    anos = meses // 12
    tempo = "mais de um ano" if anos == 1 else f"mais de {anos} anos"
    return (f"Este levantamento é de {quando}, há {meses} meses ({tempo}). "
            f"Trate o preço como referência histórica, não como cotação atual, "
            f"e edite o campo com o preço que você recebe hoje.")


def texto_conab_sobre(levantamento: dict, uf: str, nome_estado: str) -> tuple[str, str]:
    """Notas econômicas do Sobre ligadas à praça selecionada."""
    praca = levantamento["praca"]
    data = levantamento["levantamento_extenso"]
    nota_preco = esc_md(levantamento["textos"]["nota_preco"])
    nota_custo = esc_md(levantamento["textos"]["nota_custo"])
    preco = brl_md(levantamento["preco_recebido_saca"], 2)
    if uf == "PA":
        preco_md = (f"    * **Preço recebido pelo produtor (CONAB):** {preco}/sc no levantamento de {praca}, de {data}. "
                    f"É a referência de porteira adotada por padrão; o campo é editável. {nota_preco} "
                    "A série histórica usada na referência está em pesquisa/dados/conab/serie_pedro_afonso_to.csv.\n")
        custo_md = (f"{texto_conab_sobre(LEV_ESTADO, UF, NOME_ESTADO)[1]}\n''' + '''    * **Valor da Terra Nua (Receita Federal):** {("A tabela do exercício 2026 cobre 13 dos 38 municípios paraenses; nos demais, o painel informa que não há valor oficial, em vez de estimar." if UF == "PA" else "O painel não dispõe de uma tabela municipal oficial de VTN para este estado e, por isso, não estima nem reutiliza valores do Pará.")} Quando disponível, é referência fiscal para o ITR, não preço de mercado; não entra no cálculo da margem.
    *Repositório Acadêmico:* [github.com/engsoft7/dissertacao-soja-ia](https://github.com/engsoft7/dissertacao-soja-ia)

    ---
    **AgroInteligência** | Plataforma de Inteligência Preditiva para Safra de Soja — {NOME_ESTADO}
    *Machine Learning · Sensoriamento Remoto · Análise de Viabilidade Comercial*
    
    Desenvolvido com Streamlit · Dados: IBGE · MODIS · CHIRPS · ERA5-Land · MapBiomas
    ''')


