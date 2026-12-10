# -*- coding: utf-8 -*-
"""
Painel de Inteligência e Previsão de Safra de Soja — Pará

Execução:
    streamlit run app.py
"""
import hashlib
import importlib
import model as M
# O Streamlit Cloud, ao receber um push, roda o app.py novo e mantém na
# memória o model.py de antes: o painel caiu com KeyError em 07/11/2026,
# quando o app.py novo pediu um campo que o model.py velho não devolvia.
# Sem a marca da versão atual, o módulo é recarregado.
if getattr(M, "VERSAO_DO_MODULO", 0) < 4:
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
                    f"É a referência CONAB de porteira usada quando não há cotação diária válida; o campo é editável. {nota_preco} "
                    "A série histórica usada na referência está em pesquisa/dados/conab/serie_pedro_afonso_to.csv.\n")
        custo_md = (f"    * **Custo operacional (CONAB):** {praca}, {data}. O Pará não tem praça própria de custo de soja "
                    f"na extração histórica da CONAB; usa-se o cerrado vizinho como referência regional. {nota_custo} "
                    "O valor é editável e não substitui o orçamento da propriedade.\n")
    elif uf == "RO":
        preco_md = (f"    * **Preço recebido pelo produtor (CONAB):** {preco}/sc na praça de referência {praca}, no levantamento de {data}. "
                    "Rondônia não tem praça de custo na extração usada; Sorriso (MT) é a referência regional disponível, usada como fallback, não uma cotação local. "
                    f"{nota_preco} O campo é editável.\n")
        custo_md = (f"    * **Custo operacional (CONAB):** referência regional de {praca}, no levantamento de {data}. "
                    "A CONAB não oferece praça de custo em Rondônia nesta extração; não interprete o valor como orçamento específico da sua fazenda. "
                    f"{nota_custo} O campo é editável.\n")
    else:
        preco_md = (f"    * **Preço recebido pelo produtor (CONAB):** {preco}/sc na praça {praca}, referência de {nome_estado}, no levantamento de {data}. "
                    f"É a referência CONAB usada quando não há cotação diária válida. {nota_preco} O campo é editável.\n")
        custo_md = (f"    * **Custo operacional (CONAB):** referência da praça {praca}, em {nome_estado}, no levantamento de {data}. "
                    f"O valor é regional e pode não representar os custos de cada município ou propriedade. {nota_custo} O campo é editável.\n")
    return preco_md, custo_md


def aviso_custo_defasado(hoje: date | None = None, levantamento: dict | None = None) -> str | None:
    """Avisa sobre o custo antigo mesmo quando o preço diário está atualizado."""
    lev = levantamento or LEVANTAMENTO_CONAB
    meses = meses_desde_o_levantamento(hoje, lev)
    if meses is None or meses < MESES_PARA_AVISAR_CONAB:
        return None
    quando = lev.get("levantamento_extenso", "data desconhecida")
    return (f"O custo continua vindo do levantamento de {quando}, há {meses} meses. "
            "Se o seu custeio mudou desde então, edite também o campo de custo.")

# ── FONTES DA JANELA DE PLANTIO ──────────────────────────────────────────────
# O "Sobre" citava a portaria do calendário de semeadura e a safra por extenso.
# A coleta troca de portaria e de tábua do ZARC sozinha (coleta_plantio.py,
# toda semana), e o texto envelheceria em silêncio na virada da safra. Ele sai
# agora do arquivo que a coleta grava, o mesmo que a tela Janela de plantio lê.
#
# Lê o arquivo direto, sem importar plantio.py, pela mesma razão do
# levantamento da CONAB: um texto do rodapé não pode impedir o painel de abrir.
FONTES_PLANTIO_JSON = DADOS.parent / "plantio" / "fontes_plantio.json"


def fontes_do_plantio_md(arquivo: Path | None = None) -> str:
    """O que o "Sobre" diz das fontes da Janela de plantio: Markdown, numa linha só.

    Com o arquivo da coleta, cita a portaria e a safra em uso, e diz quando a
    tábua do ZARC ainda é a da safra anterior. Sem ele, descreve as fontes sem
    citar portaria nem safra. Nunca levanta exceção.
    """
    coleta = ("`coleta_plantio.py` confere os dois toda semana e passa para a portaria e a tábua "
              "novas quando elas saem.")
    try:
        lido = json.loads((arquivo or FONTES_PLANTIO_JSON).read_text(encoding="utf-8"))
        safra = str(lido["safra"])
        portaria = f"[{lido['calendario']['fonte']}]({lido['calendario']['url']})"
        safra_zarc = str(lido.get("zarc", {}).get("safra") or safra)
    except Exception as e:  # noqa: BLE001 — abrir o painel vale mais
        print(f"[painel] fontes da janela de plantio indisponiveis ({type(e).__name__}: {e})", flush=True)
        return ("calendário de semeadura e vazio sanitário da soja, da portaria da SDA/MAPA em vigor, "
                "lidos do Diário Oficial da União, e tábua de risco do Zoneamento Agrícola de Risco "
                "Climático (ZARC), dado aberto (CC BY). " + coleta)
    tabua = ("da mesma safra" if safra_zarc == safra
             else f"da safra {safra_zarc} (a da safra {safra} ainda não saiu)")
    return (f"calendário de semeadura e vazio sanitário da soja na safra {safra}, da {portaria}, lidos "
            f"do Diário Oficial da União, e tábua de risco do Zoneamento Agrícola de Risco Climático "
            f"(ZARC) {tabua}, dado aberto (CC BY). " + coleta)



# Os caminhos entram como argumento: o cache do Streamlit guarda um resultado
# por argumento, e sem ele o contorno do Pará voltaria no mapa de outro estado.
@st.cache_data
def carregar_geo(caminho: str):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except OSError:
        return None


@st.cache_data
def carregar_rios(caminho: str):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8")) if caminho else None
    except OSError:
        return None


@st.cache_data
def carregar_municipios(caminho: str):
    try:
        return pd.read_csv(caminho)
    except OSError:
        return pd.DataFrame(
            columns=[
                "cod_ibge7",
                "municipio",
                "latitude",
                "longitude"])  # type: ignore


@st.cache_data
def fase_enso(ano: int) -> str:
    """Fase do ENSO para a safra, pelo Oceanic Niño Index da NOAA.

    A safra é classificada pelo trimestre dezembro-fevereiro em que está o
    ciclo da soja (regra em atualiza_enso.py), e não pelo ano do calendário.
    É o mesmo arquivo que pinta as faixas do gráfico histórico. Devolve
    "El Niño", "La Niña" ou "neutra" — e "neutra" também quando o arquivo
    não está disponível, que é a hipótese conservadora."""
    try:
        d = json.loads(EVENTOS_ENSO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "neutra"
    if ano in d.get("el_ninos", []):
        return "El Niño"
    if ano in d.get("la_ninas", []):
        return "La Niña"
    return "neutra"


def data_atualizacao() -> str | None:
    try:
        ano, mes, dia = DATA_ATUALIZACAO.read_text().strip().split("-")
        return f"{dia}/{mes}/{ano}"
    except (OSError, ValueError):
        return None


def injetar_meta_nativas():
    """Injeta as tags 'theme-color' diretamente no index.html do Streamlit para o celular ficar nativo"""
    try:
        import streamlit, os
        index_path = os.path.join(os.path.dirname(streamlit.__file__), "static", "index.html")
        with open(index_path, "r", encoding="utf-8") as f:
            html = f.read()
        # Se as tags ainda não estiverem lá, nós as colocamos no topo do <head>
        if "theme-color" not in html:
            metas = (
                '<meta name="theme-color" media="(prefers-color-scheme: light)" content="#ffffff">'
                '<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0e1117">'
            )
            html = html.replace("<head>", f"<head>{metas}")
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(html)
    except Exception:
        pass

injetar_meta_nativas()
st.set_page_config(
    page_title="AgroInteligência — Previsão e Viabilidade de Soja",
    page_icon="🌿",
    layout="wide")

# ── ESTADO ───────────────────────────────────────────────────────────────────
# O Pará é o recorte da dissertação. Mato Grosso, Maranhão, Tocantins e Rondônia
# entram com a mesma conta e a base de pesquisa/dados/estados/ (api_backend/estados.py), como na
# API; sem as bases no disco, o seletor nem aparece.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
import estados as _estados  # noqa: E402
_UFS = [e.uf for e in _estados.disponiveis()]
UF = (st.sidebar.selectbox(
          "Estado", _UFS, key="uf_sel", format_func=lambda u: _estados.ESTADOS[u].nome,
          help="O Pará é o recorte da dissertação; os outros estados usam a mesma conta, "
               "com a base de cada um.")
      if len(_UFS) > 1 else "PA")
ESTADO = _estados.ESTADOS[UF]
NOME_ESTADO = ESTADO.nome
if UF != "PA":
    DADOS = ESTADO.base
    MUNICIPIOS = ESTADO.municipios
    GEO_PARA = ESTADO.geo
    RIOS_PARA = ESTADO.rios

try:
    theme_st = st_theme()
    is_dark = True
    if theme_st and theme_st.get("base") == "light":
        is_dark = False
except Exception:
    is_dark = True

# ── INJEÇÃO DE ESTILOS GLOBAIS PARA MOBILE (BARRAS NATIVAS) ──
css_mobile = """<style>
    @media (prefers-color-scheme: dark) {
        :root { color-scheme: dark !important; }
        html, body, .stApp, header { background-color: #0e1117 !important; }
    }
    @media (prefers-color-scheme: light) {
        :root { color-scheme: light !important; }
        html, body, .stApp, header { background-color: #ffffff !important; }
    }
    
    /* ── OTIMIZAÇÃO MAXIMA DE ESPAÇO PARA CELULAR ── */
    @media (max-width: 768px) {
        /* Reduz margens abismais nativas do Streamlit no celular */
        .block-container, [data-testid="block-container"] {
            padding-top: 1.5rem !important;
            padding-bottom: 1.5rem !important;
            padding-left: 0.5rem !important;
            padding-right: 0.5rem !important;
            max-width: 100% !important;
        }
        /* Ajuste de fontes e padding interno dos cards para evitar quebras de texto */
        .kpi-card { padding: 12px 10px !important; }
        .eco-card { padding: 14px 10px !important; }
        .kpi-value, .eco-value { font-size: 1.25rem !important; }
        .kpi-label, .eco-label { font-size: 0.6rem !important; }
        
        /* Títulos e espaçamentos do cabeçalho otimizados */
        .premium-title { font-size: 1.2rem !important; }
        .header-container { padding: 8px 0 !important; margin-bottom: 12px !important; }
        
        /* Abas mais enxutas no celular */
        .stTabs [data-baseweb="tab"] { padding: 8px 12px !important; font-size: 0.70rem !important; }
    }
    
    /* ── OTIMIZAÇÃO EXTREMA PARA SMARTPHONES PEQUENOS (<480px) ── */
    @media (max-width: 480px) {
        .block-container, [data-testid="block-container"] {
            padding-left: 0.2rem !important;
            padding-right: 0.2rem !important;
            padding-top: 1rem !important;
        }
        .premium-title { font-size: 1.1rem !important; }
        .kpi-card, .eco-card { padding: 10px 8px !important; }
        .kpi-value, .eco-value { font-size: 1.1rem !important; }
        .kpi-label, .eco-label, [data-testid="stMetricLabel"] { font-size: 0.55rem !important; }
        .stTabs [data-baseweb="tab"] { padding: 6px 8px !important; font-size: 0.65rem !important; }
    }
</style>"""
st.markdown(css_mobile, unsafe_allow_html=True)


# Paleta enxuta: cinzas neutros para quase tudo e cor só onde ela significa
# alguma coisa (sinal da margem, fase climática, marca). Quatro matizes
# concorrendo em quatro cartões de validação era ruído, não hierarquia.
CSS_VARS_LIGHT = """
        --app-bg: #fbfbfd;
        --card-bg: #ffffff;
        --card-border: rgba(0,0,0,0.08);
        --card-border-forte: rgba(0,0,0,0.16);
        --text-pure: #1d1d1f;
        --text-muted: #6e6e73;
        --text-faint: #6e6e73;   /* 5,07:1 sobre branco */
        --accent: #1a7f37;
        --accent-suave: rgba(26,127,55,0.10);
        --positivo: #1a7f37;
        --negativo: #c9252d;
        --card-shadow: 0 1px 2px rgba(0,0,0,0.04);
        --card-shadow-hover: 0 4px 16px rgba(0,0,0,0.08);
"""

CSS_VARS_DARK = """
        --app-bg: #000000;
        --card-bg: #141416;
        --card-border: rgba(255,255,255,0.09);
        --card-border-forte: rgba(255,255,255,0.20);
        --text-pure: #f5f5f7;
        --text-muted: #a1a1a6;
        --text-faint: #98989d;   /* 6,41:1 sobre o cartão */
        --accent: #30d158;
        --accent-suave: rgba(48,209,88,0.14);
        --positivo: #30d158;
        --negativo: #ff453a;
        --card-shadow: none;
        --card-shadow-hover: 0 4px 20px rgba(0,0,0,0.6);
"""

CSS_GLASS = '''<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    :root {
__VARS__
        --raio: 12px;
        --raio-pequeno: 9px;
    }

    /* ── BASE ────────────────────────────────────────────────────────── */
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        -webkit-font-smoothing: antialiased !important;
        -moz-osx-font-smoothing: grayscale !important;
        text-rendering: optimizeLegibility !important;
        background-color: var(--app-bg) !important;
        color: var(--text-pure);
    }
    [data-testid="stAppViewContainer"] {
        background-color: var(--app-bg) !important;
        background-image: none !important;
    }
    /* O Streamlit reserva um vão enorme no topo antes do primeiro elemento. */
    .block-container { padding-top: 2.5rem !important; max-width: 1180px; }
    [data-testid="stAppDeployButton"] { display: none; }
    [data-testid="stHeader"] { background: transparent !important; }

    /* Números alinham coluna a coluna, como em planilha. */
    .kpi-value, .eco-value, [data-testid="stMetricValue"],
    [data-testid="stDataFrame"], .stNumberInput input {
        font-variant-numeric: tabular-nums !important;
        font-feature-settings: "tnum" 1 !important;
    }

    /* ── CARTÕES ─────────────────────────────────────────────────────── */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 14px;
        margin: 16px 0 28px;
    }
    .eco-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 14px;
        margin-bottom: 8px;
    }

    [data-testid="stMetric"], .kpi-card, .eco-card, [data-testid="stExpander"] {
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: var(--raio);
        box-shadow: var(--card-shadow);
        transition: border-color .18s ease, box-shadow .18s ease, transform .18s ease;
    }
    .kpi-card, .eco-card { padding: 20px 22px 22px; position: relative; }
    .kpi-card:hover, .eco-card:hover, [data-testid="stMetric"]:hover {
        border-color: var(--card-border-forte);
        box-shadow: var(--card-shadow-hover);
        transform: translateY(-1px);
    }

    /* ── TIPOGRAFIA DOS CARTÕES ──────────────────────────────────────── */
    .kpi-label, .eco-label, [data-testid="stMetricLabel"] {
        font-size: 0.75rem !important;
        font-weight: 500 !important;
        color: var(--text-muted) !important;
        letter-spacing: 0 !important;
        line-height: 1.4 !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
    }
    [data-testid="stMetricLabel"] p { font-size: 0.75rem !important; }
    .kpi-value, .eco-value, [data-testid="stMetricValue"] {
        font-family: 'Inter', sans-serif !important;
        font-weight: 600 !important;
        font-size: 1.75rem !important;
        line-height: 1.15 !important;
        letter-spacing: -0.025em !important;
        color: var(--text-pure) !important;
        display: block;
        margin-top: 10px;
    }
    .eco-delta {
        font-size: 0.75rem; font-weight: 500;
        margin-top: 8px; display: block; color: var(--text-muted);
    }
    .kpi-hint {
        font-size: 0.72rem; line-height: 1.45; color: var(--text-muted);
        margin-top: 10px;
    }

    /* ── NÚMERO PRINCIPAL ────────────────────────────────────────────── */
    .hero-card {
        background: var(--card-bg); border: 1px solid var(--card-border);
        border-radius: var(--raio); box-shadow: var(--card-shadow);
        padding: 24px 26px 22px; margin-bottom: 14px;
    }
    .hero-label {
        font-size: 0.72rem; font-weight: 600; letter-spacing: 0.06em;
        text-transform: uppercase; color: var(--text-faint);
    }
    .hero-value {
        font-size: 3.1rem; font-weight: 600; letter-spacing: -0.04em;
        line-height: 1.05; color: var(--text-pure); margin-top: 10px;
        font-variant-numeric: tabular-nums; font-feature-settings: "tnum" 1;
    }
    .hero-unit {
        font-size: 1.1rem; font-weight: 500; letter-spacing: -0.01em;
        color: var(--text-muted); margin-left: 8px;
    }
    .hero-foot {
        font-size: 0.78rem; color: var(--text-muted); margin-top: 12px;
        padding-top: 12px; border-top: 1px solid var(--card-border);
    }

    /* De onde vem o número do cartão. Fica abaixo do erro típico, sem régua
       própria, porque é continuação dele e não um dado novo. */
    .hero-proc {
        font-size: 0.74rem; color: var(--text-muted); margin-top: 6px;
        line-height: 1.45;
    }

    /* Ponto de cor no rótulo: identifica o cartão sem pintar uma barra
       inteira. Nas métricas de validação não há cor nenhuma — verde ou roxo
       não querem dizer nada a respeito de um RMSE. */
    .eco-label::before {
        content: ""; display: inline-block;
        width: 6px; height: 6px; border-radius: 50%;
        margin-right: 7px; vertical-align: middle;
        background: var(--text-faint);
    }
    .eco-card.receita .eco-label::before { background: var(--positivo); }
    .eco-card.custo   .eco-label::before { background: #d97706; }
    .eco-card.margem  .eco-label::before { background: var(--text-pure); }


    /* ── CABEÇALHO ───────────────────────────────────────────────────── */
    .header-container {
        padding: 0 0 22px; border-bottom: 1px solid var(--card-border);
        margin-bottom: 28px;
    }
    .premium-title {
        font-size: 2rem; font-weight: 600; color: var(--text-pure);
        letter-spacing: -0.035em; line-height: 1.15; margin-bottom: 10px;
        background: none; -webkit-text-fill-color: initial;
    }
    .header-separator { display: none; }
    .badge-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 14px; }
    .badge {
        border-radius: 999px; border: 1px solid var(--card-border);
        padding: 3px 10px; font-size: 0.68rem; background: transparent;
        color: var(--text-muted); font-weight: 500; letter-spacing: 0.01em;
    }

    /* ── TÍTULOS DE SEÇÃO ────────────────────────────────────────────── */
    h3, [data-testid="stHeading"] h3 {
        font-size: 1.3rem !important; font-weight: 600 !important;
        letter-spacing: -0.02em !important; color: var(--text-pure) !important;
        margin-top: 8px !important;
    }
    [data-testid="stCaptionContainer"] p {
        color: var(--text-muted) !important; font-size: 0.82rem !important;
        line-height: 1.5 !important;
    }

    /* ── BARRA LATERAL ───────────────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: var(--card-bg) !important;
        border-right: 1px solid var(--card-border);
    }
    [data-testid="stSidebar"] h3 {
        font-size: 0.72rem !important; font-weight: 600 !important;
        text-transform: uppercase !important; letter-spacing: 0.07em !important;
        color: var(--text-faint) !important; margin-bottom: 4px !important;
    }
    [data-testid="stSidebar"] label { font-size: 0.8rem !important; }

    /* ── CONTROLES ───────────────────────────────────────────────────── */
    .stSelectbox > div > div,
    .stNumberInput > div > div > input,
    .stTextInput > div > div > input {
        background: var(--app-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: var(--raio-pequeno) !important;
        color: var(--text-pure) !important; font-weight: 400;
        box-shadow: none !important; transition: border-color .15s ease;
    }
    .stSelectbox > div > div:focus-within,
    .stNumberInput > div > div > input:focus {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px var(--accent-suave) !important;
    }
    .stButton > button, [data-testid="stDownloadButton"] > button {
        border-radius: var(--raio-pequeno) !important;
        border: 1px solid var(--card-border) !important;
        background: var(--card-bg) !important; color: var(--text-pure) !important;
        font-weight: 500 !important; font-size: 0.84rem !important;
        padding: 8px 16px !important; transition: all .15s ease;
    }
    .stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
        border-color: var(--card-border-forte) !important;
        background: var(--app-bg) !important;
    }
    [data-baseweb="radio"] { font-size: 0.85rem; }

    .stTabs [data-baseweb="tab-list"] {
        gap: 24px; background: transparent; border-bottom: 1px solid var(--card-border);
        padding: 0; box-shadow: none; border-radius: 0; margin-bottom: 16px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 4px; font-weight: 500; font-size: 0.85rem; color: var(--text-muted) !important;
        border-bottom: 2px solid transparent !important; background: transparent !important;
        border-radius: 0; margin: 0;
    }
    .stTabs [aria-selected="true"] {
        color: var(--text-pure) !important; border-bottom: 2px solid var(--text-pure) !important;
        box-shadow: none !important;
    }

    /* ── SUPERFÍCIES ─────────────────────────────────────────────────── */
    iframe { border-radius: var(--raio) !important; border: 1px solid var(--card-border) !important; box-shadow: none !important; }
    /* O detector de tema é um iframe de 2px de altura; com borda ele virava
       um risco atravessando a página logo acima do título. */
    iframe[title="streamlit_theme.st_theme"] { border: none !important; }
    [data-testid="stDataFrame"] { border-radius: var(--raio); border: 1px solid var(--card-border) !important; }
    [data-testid="stExpander"] summary { font-size: 0.85rem !important; font-weight: 500 !important; }
    [data-testid="stExpander"] details { border: none !important; }
    hr { border-color: var(--card-border) !important; margin: 32px 0 !important; }

    /* O st.metric nativo herdava o cartão sem padding nenhum e o rótulo
       encostava na borda de cima. */
    [data-testid="stMetric"] { padding: 18px 20px 20px !important; }

    /* Alertas nativos no mesmo idioma visual dos demais avisos: sem bloco
       de cor chapada, só uma barra lateral. */
    [data-testid="stAlert"] {
        background: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: var(--raio) !important;
        color: var(--text-muted) !important;
        padding: 14px 18px !important;
    }
    [data-testid="stAlert"] p { font-size: 0.88rem !important; line-height: 1.6 !important; }
    [data-testid="stAlertContainer"] { background: transparent !important; }

    /* ── TELAS ESTREITAS ─────────────────────────────────────────────── */
    @media (max-width: 768px) {
        .premium-title { font-size: 1.5rem; }
        .kpi-value, .eco-value, [data-testid="stMetricValue"] { font-size: 1.45rem !important; }
        .kpi-card, .eco-card { padding: 16px 18px 18px; }
        .stApp { padding-left: 0 !important; }
    }

    /* ── ROLAGEM ─────────────────────────────────────────────────────── */
    ::-webkit-scrollbar { width: 9px; height: 9px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: var(--card-border-forte); border-radius: 9px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--text-faint); }
</style>'''


# ── TEMA E ESTILIZAÇÃO (ÚNICA E ROBUSTA) ──
CSS_ATUAL = CSS_GLASS.replace('__VARS__', CSS_VARS_DARK if is_dark else CSS_VARS_LIGHT)
st.markdown(CSS_ATUAL, unsafe_allow_html=True)


# ── TEMA ALTAIR DARK ──


@alt.theme.register('agro_dark_terminal', enable=True)
def _altair_dark_theme_terminal():
    return alt.theme.ThemeConfig(
        {
            'background': 'transparent',
            'view': {
                'stroke': 'transparent'},
            'axis': {
                'domainColor': '#30363d',
                'gridColor': '#21262d',
                'tickColor': '#30363d',
                'labelColor': '#8b949e',
                'titleColor': '#8b949e',
                'labelFont': 'Roboto Mono, monospace',
                'titleFont': 'Inter, sans-serif',
                'titleFontWeight': 600,
                'labelFontSize': 10,
                'titleFontSize': 11,
                'gridDash': [
                    2,
                    2]},
            'legend': {
                'labelColor': '#8b949e',
                'titleColor': '#c9d1d9',
                'labelFont': 'Roboto Mono, monospace',
                'titleFont': 'Inter, sans-serif',
                'labelFontSize': 10,
                'titleFontSize': 11,
            },
            'title': {
                'color': '#c9d1d9',
                'font': 'Inter, sans-serif',
                'fontWeight': 700,
                'fontSize': 13,
                'anchor': 'start'},
            'range': {
                'category': [
                    '#3fb950',
                    '#58a6ff',
                    '#bc8cff',
                    '#d29922',
                    '#f85149',
                    '#0dd3ff',
                    '#e3b341',
                    '#8b949e'],
            },
            'line': {
                'strokeWidth': 1.5},
            'point': {
                'size': 40,
                'filled': True,
                'opacity': 0.8},
            'area': {
                'opacity': 0.25},
        })


@alt.theme.register('agro_dark_glass', enable=True)
def _altair_dark_theme_glass():
    return alt.theme.ThemeConfig(
        {
            'background': 'transparent',
            'view': {
                'stroke': 'transparent'},
            'axis': {
                'domainColor': 'rgba(255,255,255,0.15)',
                'gridColor': 'rgba(255,255,255,0.06)',
                'tickColor': 'rgba(255,255,255,0.1)',
                'labelColor': 'rgba(255,255,255,0.55)',
                'titleColor': 'rgba(255,255,255,0.7)',
                'labelFont': 'Inter',
                'titleFont': 'Inter',
                'titleFontWeight': 600,
                'labelFontSize': 11,
                'titleFontSize': 12,
            },
            'legend': {
                'labelColor': 'rgba(255,255,255,0.6)',
                'titleColor': 'rgba(255,255,255,0.7)',
                'labelFont': 'Inter',
                'titleFont': 'Inter',
                'labelFontSize': 11,
                'titleFontSize': 12,
            },
            'title': {
                'color': 'rgba(255,255,255,0.8)',
                'font': 'Inter',
                        'fontWeight': 700,
                        'fontSize': 14,
            },
            'range': {
                'category': [
                    '#81C784',
                    '#64B5F6',
                    '#CE93D8',
                    '#FFB74D',
                    '#EF5350',
                    '#4DD0E1',
                    '#FFF176',
                    '#A1887F'],
            },
            'line': {
                'strokeWidth': 2.5},
            'point': {
                'size': 60,
                'filled': True},
            'area': {
                'opacity': 0.35},
        })


if is_dark:
    alt.themes.enable('agro_dark_terminal')
else:
    alt.themes.enable('default')

def _assinatura_arquivos(*caminhos: Path) -> str:
    """Hash do conteúdo dos arquivos que alimentam o modelo e suas métricas.

    O cache_resource do Streamlit não percebe alterações no conteúdo de um
    CSV quando recebe apenas o mesmo caminho. Sem esta assinatura, o processo
    podia continuar servindo um modelo treinado com a base anterior mesmo
    depois de um push com dados novos.
    """
    digest = hashlib.sha256()
    for caminho in caminhos:
        digest.update(str(caminho).encode("utf-8"))
        try:
            digest.update(caminho.read_bytes())
        except OSError:
            digest.update(b"<arquivo-ausente>")
    return digest.hexdigest()


@st.cache_resource(show_spinner="Carregando modelos de inteligência de safra...")
def preparar(cache_buster='v4', uf: str = "PA", assinatura_dados: str = ""):
    # assinatura_dados participa da chave do cache; o conteúdo é calculado
    # antes da chamada, portanto uma nova base força o retreino do modelo.
    df = M.carregar(str(_estados.ESTADOS[uf].base))
    est = M.Estimador().treinar(df)
    metricas = None
    try:
        # As métricas gravadas são as do Pará; nos outros estados, calculadas aqui.
        salvas = json.loads(METRICAS_SALVAS.read_text(encoding="utf-8")) if uf == "PA" else {}
        if salvas.get("registros") == len(df):
            est.rmse, est.mae = salvas["rmse"], salvas["mae"]
            est.r2, est.r2_baseline = salvas["r2"], salvas["r2_baseline"]
            metricas = salvas
    except (OSError, ValueError, KeyError):
        pass
    if metricas is None:
        metricas = est.validar(df)
    return df, est, metricas


assinatura_dados = _assinatura_arquivos(_estados.ESTADOS[UF].base, METRICAS_SALVAS)
df, estimador, metricas = preparar(cache_buster='v4', uf=UF, assinatura_dados=assinatura_dados)

_muni = carregar_municipios(str(MUNICIPIOS))
_cod_por_nome = df.drop_duplicates("municipio").set_index("municipio")[
    "cod_ibge7"].to_dict()
_nome_por_cod = _muni.set_index("cod_ibge7")["municipio"].to_dict()
NOME_EXIBICAO = {
    m: _nome_por_cod.get(
        _cod_por_nome.get(m),
        m) for m in df.municipio.unique()}


# ── o que o painel e o aplicativo mostram igual ──────────────────────────────
# As mesmas regras do aplicativo (Safra.kt e Pracas.kt), para os dois produtos
# darem a mesma safra, o mesmo preço padrão e o mesmo histórico do IBGE.
def ano_da_safra_em_curso(hoje: date | None = None) -> int:
    """Ano de colheita da safra em curso. O IBGE identifica a safra pelo ano
    da colheita; no Pará a soja é colhida até julho, e de agosto em diante a
    colheita seguinte já é a do ano que vem."""
    hoje = hoje or date.today()
    return hoje.year + 1 if hoje.month >= 8 else hoje.year


@st.cache_data(ttl=7200, show_spinner=False)
def _pracas_do_estado(uf: str = "PA") -> list:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
        import precos_para
        return precos_para.pracas_do_estado(uf)
    except Exception as e:  # rede ou formato da fonte
        print(f"[painel] cotações das praças indisponíveis: {type(e).__name__}: {e}",
              flush=True)
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def _conab_mensal(uf: str = "PA") -> dict | None:
    """Média do mês da CONAB no estado (precos_conab.py, no api_backend), ou None."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
        import precos_conab
        return precos_conab.mensal(uf)
    except Exception as e:  # noqa: BLE001 — sem o arquivo da coleta, a página abre igual
        print(f"[painel] média mensal da CONAB indisponível: {type(e).__name__}: {e}", flush=True)
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def _conab_semanal_regional(uf: str = "PA") -> list[dict]:
    """Últimos preços semanais da CONAB por região imediata, nunca municipal."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
        import precos_conab
        return precos_conab.semanal_regional(uf)
    except Exception as e:  # noqa: BLE001 — o painel abre mesmo sem o arquivo regional
        print(f"[painel] série regional da CONAB indisponível: {type(e).__name__}: {e}", flush=True)
        return []


def variacao_semanal_md(variacao) -> str:
    """", ▲ R$ 1,20 na semana" (ou ▼, ou "estável na semana"); "" sem semana anterior."""
    try:
        v = round(float(variacao), 2)
    except (TypeError, ValueError):
        return ""
    if v == 0:
        return ", estável na semana"
    return f", {'▲' if v > 0 else '▼'} {brl_md(abs(v), 2)} na semana"


def referencia_conab_regional_md(regioes: list[dict]) -> str:
    """Resumo curto, com a geografia regional explícita e a variação na semana."""
    if not regioes:
        return ""
    itens = [
        f"{r['regiao_imediata']} {brl_md(float(r['preco_saca']), 2)}/sc "
        f"({datetime.strptime(r['fim'], '%Y-%m-%d').strftime('%d/%m/%Y')}"
        f"{variacao_semanal_md(r.get('variacao_saca'))})"
        for r in regioes[:5]
    ]
    return " **CONAB semanal por região imediata (não municipal):** " + "; ".join(itens) + "."


def referencia_conab_md(conab: dict | None, no_estado: str) -> str:
    """A frase da média do mês da CONAB para a legenda do preço, ou "" sem dado.

    É preço de porteira e média do mês: o mês vai junto, para não passar por
    preço de hoje. A mesma linha que o aplicativo mostra no Mercado.
    """
    if not conab:
        return ""
    try:
        ano, mes = conab["mes"].split("-")
        preco = float(conab["preco_saca"])
    except (KeyError, TypeError, ValueError, AttributeError):
        return ""
    return (f" **Referência oficial:** CONAB, preço recebido pelo produtor {no_estado}, "
            f"média de {mes}/{ano}: {brl_md(preco, 2)}/sc.")


def _sem_acento(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower())
                   if unicodedata.category(c) != "Mn")


_COORD_PRACAS_EXTRA = {"barcarena": (-1.5058, -48.6258), "belem": (-1.4558, -48.5039),
                       "parauapebas": (-6.0678, -49.9037)}


def praca_para_usar(municipio: str, hoje: date | None = None) -> dict | None:
    """A cotação diária que o painel oferece como preço padrão: entre as praças
    do estado selecionado atualizadas na última semana, a mais perto da sede do município."""
    import math
    hoje = hoje or date.today()
    em_dia = []
    for p in _pracas_do_estado(UF):
        try:
            idade = (hoje - date.fromisoformat(p["data"])).days
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= idade <= 7:
            em_dia.append(p)
    if not em_dia:
        return None
    linha = _muni[_muni.cod_ibge7 == _cod_por_nome.get(municipio)]
    if linha.empty:
        return max(em_dia, key=lambda p: p["data"])
    la0, lo0 = math.radians(float(linha.latitude.iloc[0])), math.radians(float(linha.longitude.iloc[0]))
    coords = {_sem_acento(n): (la, lo) for n, la, lo in
              zip(_muni.municipio, _muni.latitude, _muni.longitude)}
    if UF == "PA":
        coords.update(_COORD_PRACAS_EXTRA)

    def distancia(p):
        c = coords.get(_sem_acento(p["praca"]))
        if c is None:
            return float("inf")
        la1, lo1 = math.radians(c[0]), math.radians(c[1])
        a = (math.sin((la1 - la0) / 2) ** 2
             + math.cos(la0) * math.cos(la1) * math.sin((lo1 - lo0) / 2) ** 2)
        return 2 * 6371 * math.asin(math.sqrt(a))
    return min(em_dia, key=distancia)


@st.cache_data(show_spinner=False)
def carregar_pam_oficial(uf: str = "PA") -> dict:
    """Produtividade de todas as safras publicadas pelo IBGE nos municípios da
    base, inclusive as que a máscara do MapBiomas não captou (ver
    api_backend/historico_oficial.py)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
    import historico_oficial
    return historico_oficial.carrega_pam(_estados.ESTADOS[uf].pam)


def disp(municipio: str) -> str:
    return NOME_EXIBICAO.get(municipio, municipio)


EXIBICAO_PARA_INTERNO = {disp(m): m for m in df.municipio.unique()}


@st.cache_data
def _soja_por_municipio(uf: str = "PA"):
    if _muni.empty:
        return pd.DataFrame()
    recente = df[df.ano >= df.ano.max() - 4]
    agg = (recente.groupby("cod_ibge7")
           .agg(area=("soy_area_ha", "mean"), rend=(M.ALVO, "mean"))
           .reset_index())
    return agg.merge(_muni, on="cod_ibge7", how="inner")


_VIRIDIS = ["#440154", "#3b528b", "#21918c", "#5ec962", "#fde725"]


def construir_mapa(sel_interno: str, comp_interno: str | None = None, is_dark: bool = True):
    geo = carregar_geo(str(GEO_PARA))
    pts = _soja_por_municipio(UF)
    # Sem o contorno, o Pará não tem mapa (sempre o teve); os outros estados
    # saem só com os pontos até a malha do IBGE chegar.
    if (geo is None and UF == "PA") or pts.empty:
        return None, {}, None

    cod_sel = _cod_por_nome.get(sel_interno)
    cod_comp = _cod_por_nome.get(comp_interno) if comp_interno else None

    latmin, latmax = pts.latitude.min(), pts.latitude.max()
    lonmin, lonmax = pts.longitude.min(), pts.longitude.max()

    # Sem basemap de terceiro: o mapa é desenhado só com as geometrias que já
    # estão versionadas no repositório (contorno do Pará e rios). Os tiles do
    # CartoDB passaram a responder "API key required" e derrubaram o mapa do app
    # publicado; qualquer outro provedor gratuito é a mesma aposta, sujeita à
    # mudança de política de quem hospeda. Sem tiles, o painel não depende de
    # serviço externo em tempo de execução para desenhar o panorama.
    fundo_mapa = "#12151a" if is_dark else "#eef1f4"
    fill_color = "#1b2d1b" if is_dark else "#e3efe4"
    border_color = "#3f5f3f" if is_dark else "#7cb17f"
    limites = ((-10.5, 3.5, -60.0, -45.0) if UF == "PA" else
               (latmin - 3, latmax + 3, lonmin - 4, lonmax + 4))
    m = folium.Map(
        location=[(latmin + latmax) / 2, (lonmin + lonmax) / 2],
        tiles=None,
        zoom_start=6,
        min_zoom=5,
        max_zoom=12,
        max_bounds=True,
        min_lat=limites[0],
        max_lat=limites[1],
        min_lon=limites[2],
        max_lon=limites[3],
        control_scale=True,
        prefer_canvas=True
    )
    if geo is not None:
        folium.GeoJson(
            geo,
            name=NOME_ESTADO,
            interactive=False,
            smooth_factor=1.0,
            style_function=lambda f: {
                "fillColor": fill_color,
                "color": border_color,
                "weight": 1.4,
                "fillOpacity": 1.0}).add_to(m)

    rios = carregar_rios(str(RIOS_PARA) if RIOS_PARA else "")
    if rios is not None and rios.get("features"):
        folium.GeoJson(
            rios,
            name="Rios",
            interactive=False,
            smooth_factor=1.0,
            style_function=lambda f: {
                "color": "#4a90d9",
                "weight": 1.3,
                "opacity": 0.85}).add_to(m)

    rmin, rmax = float(pts.rend.min()), float(pts.rend.max())
    cmap = cm.LinearColormap(_VIRIDIS, vmin=rmin, vmax=rmax)
    amax = float(pts.area.max())
    nome_para_interno = {}

    for r in pts.itertuples():  # type: ignore
        nome = disp(r.municipio)  # type: ignore
        nome_para_interno[nome] = r.municipio  # type: ignore

        selec_prin = (r.cod_ibge7 == cod_sel)  # type: ignore
        selec_comp = (r.cod_ibge7 == cod_comp)  # type: ignore

        cor_borda = "#B00020" if selec_prin else (
            "#2E75B6" if selec_comp else "white")
        peso_borda = 3.5 if (selec_prin or selec_comp) else 0.7

        folium.CircleMarker(
            location=[r.latitude, r.longitude],  # type: ignore
            radius=3 + 10 * math.sqrt(r.area / amax),  # type: ignore
            color=cor_borda,
            weight=peso_borda,
            # type: ignore
            # type: ignore
            fill=True, fill_color=cmap(r.rend), fill_opacity=0.9,  # type: ignore
            tooltip=nome
        ).add_to(m)

    m.fit_bounds([[latmin, lonmin], [latmax, lonmax]])
    m.get_root().html.add_child(folium.Element(
        "<style>"
        ".leaflet-control-attribution { font-size: 8px !important;"
        " transform: scale(0.65); transform-origin: bottom right;"
        " opacity: 0.5; background: transparent !important; }"
        f".leaflet-container {{ background: {fundo_mapa} !important; }}"
        "</style>"))
    return m, nome_para_interno, (rmin, rmax)


atualizada_em = data_atualizacao()
html_atualizacao = f'· <span style="color:var(--text-pure); font-weight:600;"> {atualizada_em}</span>' if atualizada_em else ''

st.markdown(f"""
<div class="header-container">
    <div class="premium-title">AgroInteligência — Previsão e Viabilidade de Safra</div>
    <div style="font-size:0.9rem; color:var(--text-muted); margin-top:4px;">Estado selecionado: <b>{NOME_ESTADO}</b></div>
    <div style="font-size:0.82rem; color:var(--text-muted); margin-top:4px;">
        <span style="color:var(--text-pure); font-weight:600;">{len(df)}</span> registros ·
        <span style="color:var(--text-pure); font-weight:600;">{df.municipio.nunique()}</span> municípios ·
        <span style="color:var(--text-pure); font-weight:600;">{df.ano.min()}–{df.ano.max()}</span>
        {html_atualizacao}
    </div>
    <div class="badge-row">
        <span class="badge">MODIS</span>
        <span class="badge">CHIRPS</span>
        <span class="badge">ERA5-Land</span>
        <span class="badge">MapBiomas</span>
    </div>
</div>
""", unsafe_allow_html=True)

def qtd(v: float, sinal: str = "") -> str:
    if unidade == "kg/ha":
        return f"{v * fator:{sinal},.0f}".replace(",", ".")
    return f"{v * fator:{sinal}.1f}".replace(".", ",")


def br(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


def dec(v: float, casas: int = 1) -> str:
    """Número decimal com vírgula, como o resto da interface."""
    return f"{v:.{casas}f}".replace(".", ",")


def resultado_por_hectare(sacas_ha: float, preco: float,
                          custo_do_usuario: float | None = None) -> tuple[float, float | None, bool]:
    """Resultado por hectare e, sem o custo aberto por item, pelos dois rateios.

    Devolve (valor exibido, valor pelo outro rateio, sinal é incerto).

    Com o custo aberto por item (planilha da série histórica da CONAB, em
    custo_por_componente), o resultado tem um valor só: quase todo o custo é
    por hectare, e só o transporte externo (por saca) e a CESSR (fração da
    receita) acompanham a produção.

    Sem os itens, o custo variável por saca pode ser tratado como fixo por
    hectare ou como proporcional à produção, e entre os dois extremos o SINAL
    do resultado se inverte quando a produtividade supera a de referência e a
    margem é estreita (a 52 sc/ha e R$ 105,09, de +R$ 188 a -R$ 153 por
    hectare). Aí o painel mostra os dois em vez de dar um por decidido.

    Com custo informado pelo usuário não há o que repartir: é o número dele.
    """
    receita = sacas_ha * preco
    if custo_do_usuario is not None:
        return receita - custo_do_usuario, None, False
    # O levantamento do estado escolhido (LEV_ESTADO, definido depois da
    # escolha do município); nos testes, que executam só esta função, o do Pará.
    lev = globals().get("LEV_ESTADO", LEVANTAMENTO_CONAB)
    comp = lev.get("custo_por_componente")
    if comp:
        custo = comp["area_ha"] + (comp["transporte_saca"] + comp["taxa_receita"] * preco) * sacas_ha
        return receita - custo, None, False
    por_hectare = receita - lev["custo_operacional_ha"]
    variavel = lev.get("custo_variavel_saca")
    fixo_sc = lev.get("custo_fixo_saca")
    prod_ref = lev.get("produtividade_referencia_sc_ha")
    if variavel is None or fixo_sc is None or prod_ref is None:
        return por_hectare, None, False
    por_saca = receita - (variavel * sacas_ha + fixo_sc * prod_ref)
    return por_hectare, por_saca, (por_hectare > 0) != (por_saca > 0)


def esc_md(texto: str) -> str:
    """Escapa o cifrão em texto vindo do levantamento da CONAB.

    Mesma razão de brl_md: o Streamlit lê "$...$" como LaTeX, e a nota sobre o
    preço traz dois valores em reais na mesma frase — sem escapar, o trecho
    entre eles vira fórmula em monoespaçado.
    """
    return texto.replace("$", r"\$")


def brl_md(v: float, dec: int = 0) -> str:
    """brl() para markdown puro.

    O Streamlit trata $...$ como LaTeX, então dois valores em reais na mesma
    string viram uma fórmula com o texto do meio em monoespaçado. Dentro de
    HTML (unsafe_allow_html) isso não acontece e brl() serve direto.
    """
    return brl(v, dec).replace("$", r"\$")


def brl(v: float, dec: int = 0) -> str:
    """Sinal antes do símbolo, como se escreve em português, e sem
    produzir "-R$ 0" para um valor que arredonda a zero."""
    s = f"{abs(v):,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    negativo = v < 0 and float(f"{abs(v):.{dec}f}") > 0
    return f"{'-' if negativo else ''}R$ {s}"


# A cotação física por praça da Notícias Agrícolas saiu do painel em 14/11/2026:
# desde 12/11 o site exige um desafio do Cloudflare e barra acesso automático
# (issue #187). O preço do dia vem das praças do Pará na Agrolink.


# Estimativa do preço no Pará: Chicago do último mês, dia a dia, com a base
# mensal do Pará somada a cada vela. Dez minutos de cache: a cotação de bolsa
# já vem com atraso de 10 a 15, e a base muda uma vez por dia.
@st.cache_data(ttl=600)
def buscar_preco_para():
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
        import mercado
        import precos_para
        cot = mercado.cotacao("1mo")
        para = precos_para.estima(cot, precos_para.serie_mensal())
        if para is None:
            return None, cot
        pa = para.pop("velas_pa")
        if cot and pa:
            cot = {**cot, "velas": [{**v, "pa": p} for v, p in zip(cot["velas"], pa)]}
        return para, cot
    except Exception as e:  # noqa: BLE001 — abrir o painel vale mais
        print(f"[painel] preço do Pará indisponível: {type(e).__name__}: {e}", flush=True)
        return None, None



EIXO_BR = alt.Axis(labelExpr="replace(format(datum.value, ',.0f'), /,/g, '.')")

municipios = sorted(df.municipio.unique())

# Ao trocar de estado, o município escolhido no outro deixa de valer.
if st.session_state.get("mun_sel") not in municipios:
    _padrao = {"PA": "Paragominas", "MT": "Sorriso", "MA": "Balsas", "TO": "Porto Nacional",
               "RO": "Vilhena"}.get(UF)
    st.session_state.mun_sel = _padrao if _padrao in municipios else municipios[0]

if "last_map_click" not in st.session_state:
    st.session_state.last_map_click = None

if "mapa_soja" in st.session_state and st.session_state.mapa_soja:
    current_map_click = st.session_state.mapa_soja.get(
        "last_object_clicked_tooltip")
    if current_map_click and current_map_click != st.session_state.last_map_click:
        st.session_state.last_map_click = current_map_click
        interno = EXIBICAO_PARA_INTERNO.get(current_map_click)
        if interno and interno != st.session_state.mun_sel:
            st.session_state.mun_sel = interno


def on_dropdown_change():
    if "mapa_soja" in st.session_state and st.session_state.mapa_soja:
        st.session_state.last_map_click = st.session_state.mapa_soja.get(
            "last_object_clicked_tooltip")


# Abas focadas em inteligência comercial e gestão de risco
st.sidebar.markdown("### Navegação Principal")
tela_atual = st.sidebar.radio(
    "Tela",
    ["📍 Inteligência Territorial", "📈 Análise Histórica", "💰 Viabilidade Financeira",
     "🌦️ Tempo na lavoura", "🌱 Janela de plantio"],
    label_visibility="collapsed")
st.sidebar.divider()


st.sidebar.markdown("### Parâmetros Globais")
municipio = st.sidebar.selectbox(
    "Polo Científico / Município",
    municipios,
    key="mun_sel",
    format_func=disp,
    on_change=on_dropdown_change)

# Preço e custo da CONAB: no Pará, Pedro Afonso (TO), como sempre; nos outros
# estados, a praça da CONAB no estado mais perto da sede do município.
LEV_ESTADO = LEVANTAMENTO_CONAB
if UF != "PA":
    _linha_sede = _muni[_muni.cod_ibge7 == _cod_por_nome.get(municipio)]
    _sede = ((float(_linha_sede.latitude.iloc[0]), float(_linha_sede.longitude.iloc[0]))
             if not _linha_sede.empty else None)
    _praca_csv, _praca_rotulo = _estados.praca_conab(ESTADO, _sede)
    LEV_ESTADO = _estados.levantamento_da_praca(_praca_csv, _praca_rotulo, LEVANTAMENTO_CONAB["levantamento"],
                                                LEVANTAMENTO_CONAB["levantamento_extenso"])
    PRACA_CONAB = LEV_ESTADO["praca"]
    CUSTO_OPERACIONAL_PADRAO_HA = LEV_ESTADO["custo_operacional_ha"]
    CUSTO_TOTAL_PADRAO_HA = LEV_ESTADO["custo_total_ha"]
    PRECO_RECEBIDO_CONAB_PADRAO_SACA = PRECO_RECEBIDO_CONAB_SACA_REF = LEV_ESTADO["preco_recebido_saca"]
    CUSTO_OPERACIONAL_CONAB_SACA_REF = LEV_ESTADO["custo_operacional_saca"]
    PRODUTIVIDADE_REFERENCIA_CONAB_SC = LEV_ESTADO["produtividade_referencia_sc_ha"]

comparar = st.sidebar.toggle("Comparar com outro município", value=False)
mun_comp = None
if comparar:
    opcoes_comp = [m for m in municipios if m != municipio]
    mun_comp = st.sidebar.selectbox(
        "Município para Comparação",
        opcoes_comp,
        format_func=disp)

# Abre na safra em curso, a mesma que o aplicativo mostra no Resumo; antes
# abria na seguinte à última publicada (2026 com o aplicativo em 2027).
_safra_padrao = min(max(ano_da_safra_em_curso(), int(df.ano.max()) + 1),
                    int(df.ano.max()) + 3)
ano_alvo = st.sidebar.number_input(
    "Safra Alvo (Projeção IA)",
    min_value=int(df.ano.max()) + 1,
    max_value=int(df.ano.max()) + 3,
    value=_safra_padrao)

unidade = st.sidebar.radio(
    "Unidade de medida",
    ["sc/ha", "kg/ha"],
    horizontal=True,
    help="Vale para todos os números do painel: cartões, gráficos e tabelas.")
fator = 1 if unidade == "kg/ha" else 1 / SACA_KG

st.sidebar.markdown("### Perfil do Produtor")
baseline_ibge = estimador.estimar(municipio, int(ano_alvo))["baseline_kg_ha"]
fator_tecnologico = st.sidebar.number_input(
    "Expectativa Produtiva da Fazenda", 
    min_value=10.0, max_value=120.0, 
    value=float(baseline_ibge / 60.0), 
    step=1.0,
    format="%.1f",
    help="O modelo IA usa médias do IBGE. Se sua fazenda possui alta tecnologia (correção de solo/sementes), ajuste a base aqui para prever os ganhos/perdas climáticos em cima da sua realidade."
)
st.sidebar.caption("Baseline: Quantas sacas/ha a fazenda colhe em um ano normal?")

def info_popover(explicacao: str, rotulo: str = "Ver explicação") -> None:
    """Mostra explicações sob demanda, sem ocupar espaço permanente na tela."""
    with st.popover("ⓘ", help=rotulo):
        st.markdown(explicacao)


def titulo_com_info(titulo: str, explicacao: str, nivel: str = "subheader") -> None:
    """Título enxuto com explicação opcional em um ícone de informação."""
    col_titulo, col_info = st.columns([0.94, 0.06])
    with col_titulo:
        getattr(st, nivel)(titulo)
    with col_info:
        with st.popover("ⓘ"):
            st.markdown(explicacao)


def ajustar_r(r_dict):
    """Troca a média do IBGE pela expectativa que o produtor informou.

    A expectativa é declarada para uma safra normal, e `baseline_ibge` é a
    do mesmo ano de referência. A tendência tecnológica que o modelo projeta
    daquele ano até a safra alvo continua valendo em cima dela — sem isso, o
    seletor de Safra Alvo mudava o rótulo e devolvia sempre o mesmo número.
    """
    r2 = r_dict.copy()
    deriva_da_tendencia = r_dict["baseline_kg_ha"] - baseline_ibge
    r2["baseline_kg_ha"] = fator_tecnologico * 60.0 + deriva_da_tendencia
    r2["estimativa_kg_ha"] = r2["baseline_kg_ha"] + r2["correcao_climatica_kg_ha"]
    return r2

st.sidebar.divider()

# ==============================================================================
# ABA 1: MAPA E PREVISÃO

# ==============================================================================
if tela_atual == "📍 Inteligência Territorial":
    # ── FASE CLIMÁTICA DA SAFRA ALVO ──
    # Antes este bloco tinha has_severe fixo em False e anunciava "fase neutra"
    # em qualquer safra. Agora consulta o mesmo índice da NOAA que pinta as
    # faixas do gráfico histórico.
    fase = fase_enso(int(ano_alvo))
    if fase == "El Niño":
        cor_faixa, texto_fase = "#d97706", (
            "safra classificada como **El Niño** pelo Oceanic Niño Index (NOAA). " +
            ("No histórico do Pará (2001-2024), safras de El Niño ficaram em média "
             "acima da tendência; as maiores quebras vieram em safras de La Niña." if UF == "PA" else
             "A projeção abaixo considera o clima observado, não a fase em si."))
    elif fase == "La Niña":
        cor_faixa, texto_fase = "#2563eb", (
            "safra classificada como **La Niña** pelo Oceanic Niño Index (NOAA). " +
            ("No histórico do Pará (2001-2024), quatro das cinco piores safras foram de "
             "La Niña. " if UF == "PA" else "") +
            "A projeção abaixo considera o clima observado, não a fase em si.")
    else:
        cor_faixa, texto_fase = "#737373", (
            "safra sem El Niño ou La Niña registrado pelo Oceanic Niño Index (NOAA). "
            "A projeção assume condições próximas das médias da última década.")
    st.markdown(f"""
    <div style="padding:11px 15px; background:var(--card-bg);
                border:1px solid var(--card-border); border-left:3px solid {cor_faixa};
                border-radius:var(--raio); margin-bottom:18px; font-size:0.88rem;
                line-height:1.45; color:var(--text-muted);">
        <b style="color:var(--text-pure);">{disp(municipio)}</b> · Safra {ano_alvo} ·
        Fase climática: <b style="color:var(--text-pure);">{fase}</b>
    </div>
    """, unsafe_allow_html=True)
    info_popover(texto_fase, "Entenda a fase climática")

    titulo_com_info(
        "Qualidade do modelo de previsão",
        f"Validação temporal: cada safra é prevista por um modelo treinado sem "
        f"aquele ano. Avaliação feita sobre {metricas['n']} safras e "
        f"{df.municipio.nunique()} municípios. O erro típico é apresentado "
        "nos cartões abaixo; R² mede quanto da variação entre safras o modelo explica.",
        nivel="markdown")
    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label">Erro típico (RMSE)</div>
            <div class="kpi-value">± {qtd(metricas['rmse'])} {unidade}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Erro relativo (rRMSE)</div>
            <div class="kpi-value">{dec(metricas['rrmse'])}%</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">R² do modelo</div>
            <div class="kpi-value">{dec(metricas['r2'], 3)}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">R² da tendência (referência)</div>
            <div class="kpi-value">{dec(metricas['r2_baseline'], 3)}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    info_popover(
        "RMSE: erro típico da previsão, na unidade da produtividade; quanto menor, melhor. "
        "rRMSE: o mesmo erro como porcentagem da produtividade média. R²: quanto da variação "
        "entre safras o modelo explica. R² da tendência: a referência histórica sem clima nem satélite.",
        "Entenda os indicadores")
    
    esq, dir_ = st.columns([1, 2])
    with esq:


        with st.spinner(f"Calculando a projeção para {disp(municipio)}..."):
            r = ajustar_r(estimador.estimar(municipio, int(ano_alvo)))
        # É o número principal da tela; até aqui saía do mesmo tamanho de um
        # cartão de validação qualquer.
        # Quanto o modelo de fato acrescentou ao histórico. Declarar isso no
        # cartão é a resposta honesta à pergunta que o rótulo "Projeção IA"
        # convida: sobre uma variável-alvo em que 40,1% das safras repetem a
        # anterior, a correção climática que o modelo aprende é de menos de um
        # quilo por hectare, e o que sustenta o número é o histórico somado à
        # tendência. É o achado da dissertação aparecendo no produto — vale
        # mais dito do que descoberto por quem for ler o código.
        contrib = r['correcao_climatica_kg_ha']
        # No Pará, o achado da dissertação; nos outros estados, a repetição medida
        # na base deles, onde o clima e a vegetação explicam parte do resíduo.
        _frase_residuo = (
            "Sobre esta base, em que 40,1% dos pares de safras sucessivas repetem o valor da "
            "anterior, esse resíduo é quase todo ruído — daí a correção pequena."
            if UF == "PA" else
            f"Nesta base, {dec(M.taxa_repeticao_estadual(df))}% dos pares de safras sucessivas "
            "repetem o valor da anterior, e o clima e a vegetação explicam parte do resíduo.")
        # Vírgula decimal, como o resto do painel; e o sinal colado no número.
        contrib_txt = f"{'+' if contrib >= 0 else '−'}{abs(contrib):.1f}".replace('.', ',')
        st.markdown(f"""
        <div class="hero-card">
            <div class="hero-label">Projeção · safra {ano_alvo}</div>
            <div class="hero-value">{qtd(r['estimativa_kg_ha'])}<span
                 class="hero-unit">{unidade}</span></div>
            <div class="hero-foot">{disp(municipio)} · erro típico de
                ± {qtd(metricas['rmse'])} {unidade}</div>
            <div class="hero-proc">
                Correção climática: <b>{contrib_txt} kg/ha</b> sobre o histórico e a tendência.
            </div>
        </div>
        """, unsafe_allow_html=True)
        info_popover(
            "O MLP prevê o resíduo entre a produtividade observada e o histórico municipal somado à "
            f"tendência tecnológica. {_frase_residuo} A correção exibida é o quanto o modelo acrescenta "
            "ao histórico; o número principal continua sustentado pelo histórico e pela tendência.",
            "Como interpretar a correção do modelo")

        with st.expander("Simular outro cenário climático"):
            # O mesmo cenário da API e do aplicativo (model.associacao_climatica):
            # o efeito medido de chuva e temperatura acima ou abaixo do normal do
            # município, só com o que tem IC95 sem o zero, preso à faixa de
            # anomalias observada no estado. Antes os controles iam de toda a
            # faixa de chuva do estado e pediam à rede um ano com a chuva mudada
            # e o resto no normal, que quase não existe nos dados.
            # Um Estimador guardado em cache por uma versão anterior do módulo não
            # tem a associação: calcula-se aqui, em vez de derrubar a página.
            assoc = getattr(estimador, "associacao", None) or M.associacao_climatica(df)
            fc, ft = assoc["chuva"]["faixa"], assoc["temperatura"]["faixa"]
            sinal = lambda v, c: f"{v:+.{c}f}".replace(".", ",")
            info_popover(
                f"Os limites são a faixa observada nos {len(df)} registros da base: chuva de "
                f"{sinal(fc[0], 0)}% a {sinal(fc[1], 0)}% e temperatura de {sinal(ft[0], 1)} a "
                f"{sinal(ft[1], 1)} °C em relação ao normal de cada município. A base não tem o que "
                "dizer fora dela.")
            chuva_pct = st.slider("Chuva da safra (% em relação ao normal do município)",
                                  int(round(fc[0])), int(round(fc[1])), 0, step=5)
            temp_c = st.slider("Temperatura média (°C em relação ao normal)",
                               float(round(ft[0], 1)), float(round(ft[1], 1)), 0.0, step=0.1)

            st.divider()
            efeito = M.efeito_do_cenario(assoc, 1 + chuva_pct / 100, temp_c)
            dif = efeito["delta_kg_ha"]
            st.metric("Projeção ajustada",
                      f"{qtd(r['estimativa_kg_ha'] + dif)} {unidade}",
                      delta=f"{qtd(dif, '+')} {unidade}")

            def _frase(nome, rotulo, por):
                a = assoc[nome]
                ic = f"IC95 de {sinal(a['ic95'][0], 1)} a {sinal(a['ic95'][1], 1)}"
                if a["vale"]:
                    return f"{rotulo}: {sinal(a['kg_ha'], 1)} kg/ha {por} ({ic})"
                return f"{rotulo}: sem efeito claro ({ic}), não entra no cenário"
            info_popover(
                f"**O que este número vale.** É o efeito medido na base {ESTADO.do}, em relação ao "
                "normal de cada município, com o intervalo de confiança "
                "por reamostragem de safras. " +
                _frase("chuva", "Chuva", "por 1% acima do normal") + "; " +
                _frase("temperatura", "temperatura", "por 1 °C acima do normal") +
                f". A margem de erro do modelo é de {br(round(estimador.rmse or 0))} kg/ha.")

    with dir_:
        mapa, nome_para_interno, faixa_rend = construir_mapa(
            municipio, mun_comp, is_dark=is_dark)
        if mapa is not None:
            st.subheader("Panorama geoespacial")
            st_folium(
                mapa,
                width='stretch',
                height=430,
                returned_objects=["last_object_clicked_tooltip"],
                key="mapa_soja"
            )

            grad = ",".join(_VIRIDIS)
            html = f"""<div style="display:flex; align-items:center; gap:12px;
                        flex-wrap:wrap; font-size:0.75rem; margin:12px 0 6px;
                        padding:10px 14px; background:var(--card-bg);
                        border:1px solid var(--card-border); border-radius:var(--raio);">
                  <span style="color:var(--text-faint); font-weight:600;
                               text-transform:uppercase; letter-spacing:0.06em;">Produtividade</span>
                  <span style="font-weight:600; color:var(--text-pure);
                               font-variant-numeric:tabular-nums;">{br(faixa_rend[0] * fator) if faixa_rend else 0}</span>
                  <div style="flex:1 1 160px; height:6px; border-radius:999px;
                              background:linear-gradient(to right,{grad});"></div>
                  <span style="font-weight:600; color:var(--text-pure);
                               font-variant-numeric:tabular-nums;">{br(faixa_rend[1] * fator) if faixa_rend else 0}</span>
                  <span style="color:var(--text-muted);">{unidade}</span>
                </div>"""
            st.markdown(html, unsafe_allow_html=True)
            info_popover(
                "**Dica:** Clique em qualquer ponto do mapa para alternar o município selecionado (Vermelho = Principal | Azul = Comparação).")
            info_popover(
                "**Geometrias:** contorno do estado da malha municipal do IBGE e "
                "rios do Natural Earth, ambos versionados em `pesquisa/dados/`. "
                "O mapa não usa camada de terceiros em tempo de execução.")

# ==============================================================================
# ABA 2: SÉRIES HISTÓRICAS & CLIMA
# ==============================================================================
if tela_atual == "📈 Análise Histórica":
    if mun_comp:
        serie = df[df.municipio.isin([municipio, mun_comp])].sort_values([
            "municipio", "ano"])  # type: ignore
    else:
        serie = df[df.municipio == municipio].sort_values(
            "ano")  # type: ignore

    # Safras que o IBGE publicou e a base do modelo não tem (sem soja na
    # máscara do MapBiomas naquele ano): o aplicativo as mostra desde 06/11/2026,
    # e o painel também, para os dois contarem a mesma história do município.
    _pam = carregar_pam_oficial(UF)
    _extras = []
    for _m in serie.municipio.unique():
        _cod = _cod_por_nome.get(_m)
        _anos = set(serie.loc[serie.municipio == _m, "ano"].astype(int))
        for _ano, _v in (sorted(_pam.get(int(_cod), {}).items()) if _cod is not None else []):
            if _ano not in _anos and _ano <= int(df.ano.max()):
                _extras.append({"municipio": _m, "ano": _ano, M.ALVO: _v})
    serie_obs = serie[["municipio", "ano", M.ALVO]]
    if _extras:
        serie_obs = pd.concat([serie_obs, pd.DataFrame(_extras)], ignore_index=True)
    serie_obs = serie_obs.sort_values(["municipio", "ano"])

    st.subheader("Evolução histórica da produtividade")

    serie_plot = serie.assign(
        produtividade=serie[M.ALVO] * fator,
        produtividade_rotulo=[qtd(v) for v in serie[M.ALVO]],
        area_rotulo=[br(a) for a in serie["soy_area_ha"]],
        repetido=serie.groupby("municipio")[M.ALVO].diff().eq(0).fillna(False),
        Nome=[disp(m) for m in serie["municipio"]]
    )

    from ui.charts import plot_produtividade, plot_area
    import plotly.graph_objects as go

    # As três safras à frente da última publicada, uma por município — os
    # mesmos três anos que a API entrega ao aplicativo em /api/previsao, e que
    # ele desenha tracejados desde sempre. O painel só mostrava a projeção como
    # número, na outra tela.
    def _projecao(municipios):
        linhas = []
        # A mesma safra-pivô para todos: a última da base. Partir da última
        # safra de cada município projetava 2018 a 2020 para Pau D'Arco, que
        # saiu da máscara do MapBiomas em 2017 (a API fazia o mesmo).
        ano_pivo = int(df.ano.max())
        for m in municipios:
            if df[df.municipio == m].empty:
                continue
            hist = serie_obs[serie_obs.municipio == m]
            # A safra-pivô entra com o valor observado, e não com o previsto:
            # é o que faz o tracejado sair de cima da linha cheia. Sem ela na
            # base, o tracejado começa solto.
            if (hist.ano == ano_pivo).any():
                linhas.append({
                    "ano": ano_pivo, "Nome": disp(m), "previsto": False,
                    "produtividade": float(hist[hist.ano == ano_pivo][M.ALVO].iloc[0]) * fator,
                    "margem": 0.0,
                })
            for adiante in range(1, 4):
                r = estimador.estimar(m, ano_pivo + adiante)
                linhas.append({
                    "ano": ano_pivo + adiante, "Nome": disp(m), "previsto": True,
                    "produtividade": r["estimativa_kg_ha"] * fator,
                    "margem": r["margem_kg_ha"] * fator,
                })
        return pd.DataFrame(linhas)

    projecao = _projecao([municipio, mun_comp] if mun_comp else [municipio])
    
    # Sem a barra de ferramentas do Plotly: ela cobria a legenda, e os dois
    # gestos que a legenda abaixo promete — arrastar para dar zoom, dois
    # toques para resetar — são da tela, não dela. Exportar dado continua nos
    # botões de CSV logo abaixo.
    SEM_BARRA = {"displayModeBar": False}

    st.plotly_chart(
        plot_produtividade(serie_obs.assign(produtividade=serie_obs[M.ALVO] * fator,
                                            Nome=[disp(m) for m in serie_obs["municipio"]]),
                           is_dark=is_dark, unidade=unidade, projecao=projecao),
        width="stretch", config=SEM_BARRA)
    info_popover(
        "O trecho tracejado é projeção, não safra publicada: são as três "
        "seguintes à última do IBGE, e o hover traz a margem de cada uma. "
        "Sem clima observado para elas, o modelo usa a média climática do "
        "município — o que sobra, ali, é a tendência. A linha cheia traz todas "
        "as safras que o IBGE publicou, inclusive as que a máscara do MapBiomas "
        "não captou e que, por isso, ficam fora do modelo.")
    info_popover("Gráfico interativo: arraste para selecionar um período, dois toques para resetar o zoom.")

    st.subheader("Expansão da área plantada")
    st.plotly_chart(plot_area(serie_plot, is_dark=is_dark),
                    width="stretch", config=SEM_BARRA)

    b1, b2 = st.columns(2)
    b1.download_button(
        "Exportar histórico do município (CSV)",
        serie.to_csv(
            index=False).encode("utf-8"),
        file_name=f"soja_{municipio.lower().replace(' ', '_')}.csv",
        mime="text/csv")
    b2.download_button(
        "Exportar base completa (CSV)",
        DADOS.read_bytes(),
        file_name=DADOS.name,
        mime="text/csv")

# ==============================================================================
# ABA 3: ANÁLISE ECONÔMICA & MERCADO
# ==============================================================================
if tela_atual == "💰 Viabilidade Financeira":
    titulo_com_info(
        "Simulador de viabilidade financeira",
        "Preço e custo começam com referências regionais e podem ser editados. "
        "Informe os valores praticados na sua propriedade e ajuste a expectativa "
        "produtiva na barra lateral para aproximar a simulação da realidade da fazenda.",
        nivel="markdown")
    info_popover("Ajuste preço, custo e produtividade para simular o resultado da sua fazenda.")

    with st.spinner("Processando margem de lucro com IA Georreferenciada..."):
        r_eco = ajustar_r(estimador.estimar(municipio, int(ano_alvo)))

    col_eco1, col_eco2 = st.columns(2)
    try:
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
        from financas import get_financas, CUSTO_REFERENCIA_HA
        r = get_financas(municipio)
        custos_locais = {'custo_ha': r.get('custo_ha'), 'vtn_ha': r.get('vtn_ha')}
        preco_referencia = r.get('soja_preco_saca',
                                 PRECO_RECEBIDO_CONAB_PADRAO_SACA)
        preco_cbot = r.get('soja_preco_cbot_saca')
        if UF != "PA":
            # get_financas dá Chicago; preço e custo são os da praça da CONAB no estado.
            custos_locais = {'custo_ha': CUSTO_OPERACIONAL_PADRAO_HA, 'vtn_ha': None}
            preco_referencia = PRECO_RECEBIDO_CONAB_PADRAO_SACA
    except Exception as e:
        # O nome importado no try não existe aqui: o fallback usa a constante de
        # módulo. Foi exatamente isso que derrubou o app publicado em 30/08/2026.
        print(f"[painel] base de custos indisponivel: {type(e).__name__}: {e}",
              flush=True)
        info_popover(
            "A base de custos não pôde ser consultada agora. O custo abaixo é a "
            "referência da CONAB adotada pelo produto, o VTN não é exibido e "
            "todos os campos continuam editáveis.")
        custos_locais = {'custo_ha': CUSTO_OPERACIONAL_PADRAO_HA, 'vtn_ha': None}
        preco_referencia = PRECO_RECEBIDO_CONAB_PADRAO_SACA
        preco_cbot = None

    # O padrão é preço de PORTEIRA, da mesma praça de onde vem o custo, para a
    # margem não sair inflada. Paranaguá (porto) e CBOT (bolsa) ficam como
    # comparação: os dois estão acima do que se recebe no Pará.
    # Como no aplicativo: a cotação do dia na praça do Pará mais perto do
    # município (Agrolink) e, sem nenhuma em dia, o preço recebido da CONAB.
    praca_hoje = praca_para_usar(municipio)
    default_preco = float(praca_hoje["valor"]) if praca_hoje else float(preco_referencia)
    comparacoes = []
    if preco_cbot:
        comparacoes.append(f"futuro em Chicago convertido, {brl_md(preco_cbot, 2)}")
    # A frase que situa o preço na série vem do levantamento gerado, não
    # escrita aqui: sem ela o usuário lê o padrão como "o preço da soja",
    # quando ele pode ser o piso do triênio — e a margem é quase toda dirigida
    # por esse único parâmetro. Série em
    # pesquisa/dados/conab/serie_pedro_afonso_to.csv.
    fonte_preco = (f"**Cotação:** CONAB, preço recebido pelo produtor em "
                   f"{PRACA_CONAB}, levantamento de {LEV_ESTADO['levantamento_extenso']} "
                   f"— preço de porteira, e da mesma praça de onde vem o custo "
                   f"abaixo. {esc_md(LEV_ESTADO['textos']['nota_preco'])}")
    if praca_hoje:
        _dia = date.fromisoformat(praca_hoje["data"]).strftime("%d/%m")
        fonte_preco = (f"**Cotação:** {praca_hoje['praca']}, {_dia} (Agrolink): cotação do "
                       f"dia na praça {ESTADO.do} mais perto do município, a mesma que o "
                       f"aplicativo usa; na fazenda o preço pode ser menor, pelo frete. "
                       f"Sem cotação em dia, o padrão é o preço recebido da CONAB em "
                       f"{PRACA_CONAB} ({brl_md(PRECO_RECEBIDO_CONAB_PADRAO_SACA, 2)}), "
                       f"levantamento de {LEV_ESTADO['levantamento_extenso']}.")
    if comparacoes:
        fonte_preco += (" Para comparação: " + "; ".join(comparacoes) +
                        ". São preços de porto e de bolsa, acima do que se "
                        f"recebe na porteira {ESTADO.no}.")
    # A média do mês da CONAB no estado, coletada todo dia (precos-conab.yml).
    fonte_preco += referencia_conab_md(_conab_mensal(UF), ESTADO.no)
    fonte_preco += referencia_conab_regional_md(_conab_semanal_regional(UF))


    # O aviso vem antes dos campos, e não como nota de rodapé: se o preço está
    # velho, quem vai ler a margem precisa saber disso antes de lê-la.
    _aviso_conab = (aviso_de_defasagem(levantamento=LEV_ESTADO)
                     if praca_hoje is None else None)
    _aviso_custo = aviso_custo_defasado(levantamento=LEV_ESTADO)
    if _aviso_conab:
        st.warning(f"**Preço de referência possivelmente desatualizado.** {_aviso_conab}")
    if _aviso_custo:
        st.warning(f"**Custo de referência possivelmente desatualizado.** {_aviso_custo}")

    with col_eco1:
        preco = st.number_input(
            "Preço de referência da saca (R$ / 60 kg)",
            min_value=0.0,
            value=default_preco,
            step=5.0,
            help=fonte_preco)
        # A explicação completa e a origem da cotação ficam no ícone de ajuda
        # do próprio campo, sem ocupar espaço permanente na tela.
    with col_eco2:
        custo_ha = st.number_input(
            f"Custo operacional de referência — {PRACA_CONAB} (R$/ha)",
            min_value=0,
            value=int(custos_locais["custo_ha"]),
            step=100,
            help=(f"CONAB: custo operacional da soja em {PRACA_CONAB}, "
                  f"levantamento de {LEV_ESTADO['levantamento_extenso']}. "
                  f"{esc_md(LEV_ESTADO['textos']['nota_custo'])} "
                  f"{'O Pará não tem levantamento próprio. ' if UF == 'PA' else ''}"
                  f"Atenção: custo por hectare fixo, baseado em "
                  f"{PRODUTIVIDADE_REFERENCIA_CONAB_SC:.0f} sc/ha. "
                  "Custos adicionais de colheita, secagem e frete das sacas "
                  "acima dessa produtividade não estão incluídos."))
    # O Valor da Terra Nua sai dos campos editáveis e do grid de resultados.
    # Era um campo que o usuário podia alterar sem que nada na tela mudasse,
    # porque o VTN não entra em cálculo nenhum, e um cartão de patrimônio no
    # meio de três cartões de fluxo por safra, todos rotulados "R$/ha". Passa a
    # ser nota de contexto, abaixo, com o que ele de fato é: referência fiscal.
    vtn_publicado = custos_locais["vtn_ha"]

    # A produtividade também é editável, pelas mesmas razões do preço e do
    # custo: quem usa este painel — produtor, técnico de campo — pesou a carga,
    # e a estimativa sai da PAM, que esta própria pesquisa mostrou arredondar
    # para sacas inteiras e travar em platôs. Calcular a margem de quem colheu
    # 65 sacas sobre as 55 que a estatística oficial registrou não serve a
    # ninguém. O valor do modelo continua sendo o padrão e aparece ao lado.
    est_modelo_sc = r_eco["estimativa_kg_ha"] / SACA_KG
    est_sacas_ha = st.number_input(
        "Produtividade (sacas / ha)",
        min_value=0.0,
        value=float(round(est_modelo_sc, 1)),
        step=1.0,
        help="Estimativa do modelo. Se você já colheu, informe a produtividade "
             "medida: a margem passa a ser calculada sobre ela.")
    # Um rótulo só para todos os textos abaixo: chamar de "predita" um número
    # que o usuário digitou é dizer que a conta é do modelo quando não é.
    prod_e_do_usuario = abs(est_sacas_ha - est_modelo_sc) > 0.05
    rotulo_prod = "informada" if prod_e_do_usuario else "projetada"
    if prod_e_do_usuario:
        info_popover(
            f"Calculando sobre {dec(est_sacas_ha)} sc/ha, informadas por você. "
            f"O modelo estima {dec(est_modelo_sc)} sc/ha "
            f"({qtd(r_eco['estimativa_kg_ha'])} kg/ha).")
    receita_ha = est_sacas_ha * preco
    # O custo editado pelo usuário é dele: não há rateio a discutir. Só quando
    # o valor ainda é o da CONAB é que a faixa do rateio faz sentido.
    custo_e_do_usuario = abs(custo_ha - LEV_ESTADO["custo_operacional_ha"]) > 0.5
    margem_ha, margem_outro_rateio, sinal_incerto = resultado_por_hectare(
        est_sacas_ha, preco, custo_ha if custo_e_do_usuario else None)
    pct_margem = f"{margem_ha / custo_ha * 100:+.0f}%" if custo_ha else "—"
    cor_delta = 'var(--positivo)' if margem_ha >= 0 else 'var(--negativo)'
    # 'margem_incerta' é definida logo abaixo e reajusta esta cor.

    # O painel anuncia o erro típico do modelo lá em cima e depois apresentava
    # a receita como número exato. A mesma margem de erro, convertida em
    # dinheiro, é o que separa um cenário viável de um duvidoso.
    erro_sacas = metricas["rmse"] / SACA_KG
    erro_reais = erro_sacas * preco
    receita_min, receita_max = receita_ha - erro_reais, receita_ha + erro_reais
    margem_min, margem_max = margem_ha - erro_reais, margem_ha + erro_reais
    faixa_receita = f"{brl(receita_min)} a {brl(receita_max)}"
    faixa_margem = f"{brl(margem_min)} a {brl(margem_max)}"
    # Duas fontes de incerteza, e basta uma para o resultado ser inconclusivo:
    # o erro típico do modelo, que move a produtividade, e, só quando o
    # levantamento não traz o custo aberto por item, o rateio do custo variável.
    margem_incerta = (margem_min < 0 < margem_max) or sinal_incerto

    # SÍNTESE LLM (ANÁLISE GENERATIVA)
    # Quando o resultado muda de sinal dentro do erro do modelo, a síntese não
    # pode afirmar que a conta fecha no azul — era o que ela fazia, contradizendo
    # o próprio aviso logo abaixo.
    if margem_incerta:
        cor_delta = '#d97706'
    texto_ia = ""
    if margem_incerta:
        texto_ia = (
            f"<b>Resultado inconclusivo (Síntese IA):</b> a projeção central é de "
            f"{brl(margem_ha)}/ha, mas o erro típico do modelo leva o resultado de "
            f"{brl(margem_min)} a {brl(margem_max)} por hectare — a margem muda de "
            f"sinal. Com a produtividade {rotulo_prod} de <b>{dec(est_sacas_ha)} sc/ha</b>, "
            f"o cenário não permite afirmar se a lavoura fecha no azul ou no "
            f"vermelho. Ajuste preço, custo ou a expectativa produtiva da fazenda "
            f"para um cenário conclusivo.")
    elif margem_ha > 0:
        if margem_ha > (custo_ha * 0.3):
             texto_ia = f"<b>Alta Viabilidade (Síntese IA):</b> Cenário projeta lucro operacional robusto. A produtividade {rotulo_prod} de <b>{dec(est_sacas_ha)} sc/ha</b> assegura um faturamento de {brl(receita_ha)}/ha, cobrindo com folga o custeio de {brl(custo_ha)}, deixando uma margem excelente."
        else:
             texto_ia = f"<b>Alerta de Stress (Síntese IA):</b> A conta fecha no azul, mas a margem estreita de {brl(margem_ha)}/ha exige cautela. A produtividade {rotulo_prod} de <b>{dec(est_sacas_ha)} sc/ha</b> não suportará solavancos climáticos intensos sem risco de prejuízo."
    else:
        texto_ia = f"<b>Risco Operacional Crítico (Síntese IA):</b> Alerta Vermelho! Com a soja simulada a {brl(preco)} e custo elevado ({brl(custo_ha)}/ha), a IA prevê colapso econômico em {disp(municipio)}. A produtividade {rotulo_prod} de <b>{dec(est_sacas_ha)} sc/ha</b> destruiria o capital, com perdas de {brl(abs(margem_ha))} por hectare."

    st.markdown(
        f'<div style="background:var(--card-bg); border:1px solid var(--card-border);'
        f' border-left:3px solid {cor_delta}; border-radius:var(--raio);'
        f' padding:16px 18px; margin:22px 0 18px; font-size:0.9rem;'
        f' line-height:1.6; color:var(--text-muted);">{texto_ia}</div>',
        unsafe_allow_html=True)

    st.markdown(f"""
    <div class="eco-grid">
        <div class="eco-card receita" title="Produtividade adotada multiplicada pelo preço da saca.">
            <div class="eco-label">Receita bruta projetada (R$/ha)</div>
            <div class="eco-value">{brl(receita_ha)}</div>
            <div class="eco-delta">{faixa_receita}</div>
        </div>
        <div class="eco-card custo" title="Custo de custeio da lavoura por hectare, editável acima.">
            <div class="eco-label">Custo operacional (R$/ha)</div>
            <div class="eco-value">{brl(custo_ha)}</div>
        </div>
        <div class="eco-card margem" title="Receita bruta menos custo operacional. Não desconta terra, impostos nem financiamento.">
            <div class="eco-label">Margem operacional (R$/ha)</div>
            <div class="eco-value" style="color:{cor_delta}">{brl(margem_ha)}</div>
            <div class="eco-delta" style="color:{cor_delta}">{pct_margem} sobre o custo</div>
            <div class="eco-delta">{faixa_margem}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    info_popover(
        f"As faixas vêm do erro típico do modelo (± {dec(erro_sacas)} sc/ha, "
        f"o mesmo do cartão de validação), convertido a {brl_md(preco)} por saca: "
        f"± {brl_md(erro_reais)}/ha. A faixa cobre só o erro do modelo na "
        f"produtividade — não cobre variação de preço nem de custo, que na "
        f"prática pesam mais. A margem é receita bruta menos custo operacional: "
        f"não desconta terra, impostos nem financiamento, e o custo por hectare "
        f"não cresce junto com a produtividade projetada.")

    # Duas leituras que o número principal não entrega sozinho: quanto sobra
    # depois de remunerar terra e capital, e o que o próprio levantamento de
    # referência apurou. Sem elas a margem operacional é fácil de ler como lucro.
    renda_fatores_ha = CUSTO_TOTAL_PADRAO_HA - CUSTO_OPERACIONAL_PADRAO_HA
    margem_total = margem_ha - renda_fatores_ha
    info_popover(
        f"**A custo total:** a margem acima é operacional e não remunera o "
        f"patrimônio empregado. Descontando também a renda de fatores da CONAB "
        f"({brl_md(renda_fatores_ha, 2)}/ha, que remunera terra e capital), "
        f"sobram {brl_md(margem_total)}/ha.")
    if sinal_incerto and margem_outro_rateio is not None:
        baixo, alto = sorted((margem_ha, margem_outro_rateio))
        st.warning(
            f"**O sinal deste resultado não está determinado pelos dados.** "
            f"O levantamento em uso não traz o custo aberto por item, e não se "
            f"sabe que parcela do custo variável acompanha a área — semente, "
            f"adubo, pulverização — e que parcela acompanha a produção — "
            f"frete e CESSR. Tratando toda ela como fixa "
            f"por hectare, o resultado é {brl_md(margem_ha)}/ha; tratando toda "
            f"ela como proporcional à produção, {brl_md(margem_outro_rateio)}/ha. "
            f"O valor está entre {brl_md(baixo)} e {brl_md(alto)} por hectare, e "
            f"muda de sinal no meio do caminho. Informe o seu custeio no campo "
            f"acima para a conta deixar de depender desse rateio.")

    resultado_ref = (PRECO_RECEBIDO_CONAB_SACA_REF
                     - CUSTO_OPERACIONAL_CONAB_SACA_REF) * PRODUTIVIDADE_REFERENCIA_CONAB_SC
    info_popover(
        f"**Na praça de referência:** no mesmo levantamento da CONAB, em "
        f"{PRACA_CONAB}, o preço recebido ({brl_md(PRECO_RECEBIDO_CONAB_SACA_REF, 2)}"
        f"/sc) ficou abaixo do custo operacional "
        f"({brl_md(CUSTO_OPERACIONAL_CONAB_SACA_REF, 2)}/sc): a lavoura apurou "
        f"{brl_md(resultado_ref)}/ha ali. O resultado positivo aqui depende de a "
        f"produtividade {rotulo_prod} ({dec(est_sacas_ha)} sc/ha) superar a de "
        f"referência do levantamento ({PRODUTIVIDADE_REFERENCIA_CONAB_SC:.0f} sc/ha), "
        f"já que o custo por hectare não acompanha essa diferença.")
    if vtn_publicado is None:
        info_popover(
            f"**Valor da Terra Nua ({disp(municipio)}):** a Receita Federal não "
            f"publica VTN para este município na tabela do exercício 2026. O "
            f"painel informa isso em vez de estimar um valor.")
    else:
        info_popover(
            # duas casas: a Receita publica o VTN ao centavo e a nota existe para ser
            # conferida contra a tabela oficial
            f"**Valor da Terra Nua ({disp(municipio)}):** {brl_md(vtn_publicado, 2)}"
            f"/ha — Receita Federal, tabela do exercício 2026, classe lavoura de "
            f"aptidão boa. É referência fiscal, base de cálculo do ITR, e não "
            f"preço de mercado. É patrimônio: não entra na margem e não é campo "
            f"de simulação.")

    st.divider()

    # ── PREÇO DA SOJA NO PARÁ ────────────────────────────────────────────────
    # Ninguém publica o físico paraense ao longo do dia. A estimativa soma à
    # cotação de Chicago a base do Pará no mês (precos_para.py, no api_backend):
    # a média mensal do Pará publicada pela Agrolink menos a de Chicago em
    # reais. Sem a série, a seção some em vez de mostrar uma base inventada.
    def secao_preco_para():
        st.subheader("Preço da soja no Pará")
        para, cot_mes = buscar_preco_para()
        if not para or not para.get("meses"):
            info_popover("A série mensal do Pará não pôde ser consultada agora; "
                       "a estimativa volta quando a fonte responder.")
        else:
            # O Streamlit Cloud, ao receber um push, roda o app.py novo mas mantém
            # na memória os módulos já importados: ui.charts continuava sendo a
            # versão de antes, sem estas duas funções, e a página caía com
            # ImportError. Recarrega quando o módulo em memória está velho.
            import importlib
            import ui.charts as graficos
            if not hasattr(graficos, "plot_para_diario"):
                graficos = importlib.reload(graficos)
            plot_para_mensal, plot_para_diario = graficos.plot_para_mensal, graficos.plot_para_diario
            ultimo = para["meses"][-1]
            mes_txt = pd.Timestamp(para["mes_base"] + "-01").strftime("%m/%Y")
            m1, m2, m3 = st.columns(3)
            if para.get("estimado_brl_saca") is not None:
                m1.metric("Pará, estimado agora", brl(para["estimado_brl_saca"], 2) + "/sc")
            if cot_mes:
                m2.metric("Chicago agora, em reais", brl(cot_mes["ultimo_brl_saca"], 2) + "/sc")
            m3.metric(f"Base do Pará ({mes_txt})",
                      ("+" if para["base_brl_saca"] >= 0 else "−") + brl(abs(para["base_brl_saca"]), 2) + "/sc")
            st.plotly_chart(plot_para_mensal(para["meses"], is_dark=is_dark),
                            width="stretch", config={"displayModeBar": False})
            info_popover(
                f"Médias mensais em reais por saca. Pará: {para['fonte']}; o mês corrente "
                f"entra com a média parcial. Chicago: contrato mais próximo da CBOT, "
                f"convertido pelo dólar de cada dia. A base de cada mês é a diferença "
                f"entre as duas — em {mes_txt}, Pará {brl_md(ultimo['para'], 2)} e "
                f"Chicago {brl_md(ultimo['chicago'], 2)}.")
            if cot_mes and cot_mes.get("velas"):
                st.plotly_chart(plot_para_diario(cot_mes["velas"], is_dark=is_dark),
                                width="stretch", config={"displayModeBar": False})
                info_popover(
                    f"Último mês, dia a dia (fechamento de cada pregão). O Pará estimado é "
                    f"Chicago de cada dia somado à base do mês — estimativa, não cotação de praça. Cotação "
                    f"de bolsa com atraso de cerca de {cot_mes.get('atraso_min', 10)} min.")


    # A estimativa do Pará é um acréscimo à página: se ela falhar, por fonte,
    # formato ou módulo desatualizado no servidor, o simulador e o resto da
    # página continuam. O erro vai para o log com o tipo e a mensagem, que o
    # Streamlit Cloud esconde da tela.
    try:
        # A estimativa pela base mensal da Agrolink só existe para o Pará.
        if UF == "PA":
            secao_preco_para()
    except Exception as e:  # noqa: BLE001 — abrir a página vale mais
        print(f"[painel] seção do Pará falhou: {type(e).__name__}: {e}", flush=True)
        info_popover("A estimativa do preço no Pará está indisponível no momento.")

    st.divider()

    st.subheader("Confiabilidade dos registros oficiais")
    diag = M.diagnostico_pam(df, municipio)
    taxa_estado = M.taxa_repeticao_estadual(df)

    qa, qb, qc = st.columns(3)
    qa.metric("Repetição de dados locais",
              f"{diag['taxa']:.0f}%",
              help="Porcentagem de safras em que o histórico oficial repetiu o valor anterior.")
    qb.metric("Maior sequência travada", f"{diag['maior_sequencia']} safras")
    qc.metric(f"Média de repetição {ESTADO.no}", f"{dec(taxa_estado)}%")

    if diag["taxa"] >= taxa_estado:
        cor_qa, texto_qa = "#d97706", (
            f"<b>Repetição acima da média do estado.</b> O histórico oficial de "
            f"{disp(municipio)} repete o valor da safra anterior com frequência "
            f"maior que a média {ESTADO.do}, o que reforça a necessidade de corrigir "
            f"viés com satélite e clima.")
    else:
        cor_qa, texto_qa = "var(--positivo)", (
            f"<b>Repetição abaixo da média do estado.</b> O histórico oficial de "
            f"{disp(municipio)} varia mais entre safras que a média {ESTADO.do}.")
    st.markdown(
        f'<div style="background:var(--card-bg); border:1px solid var(--card-border);'
        f' border-left:3px solid {cor_qa}; border-radius:var(--raio);'
        f' padding:15px 18px; margin-top:6px; font-size:0.88rem; line-height:1.6;'
        f' color:var(--text-muted);">{texto_qa}</div>',
        unsafe_allow_html=True)

    st.divider()

    # ------------------------------------------------------ PANORAMA GERAL DO ESTADO
    titulo_com_info(
        "Ranking dos polos produtivos",
        f"Ordenado pelo faturamento bruto estimado, usando {brl_md(preco)} por saca. "
        "Confira também a coluna Total de Safras: municípios com apenas uma safra "
        "podem aparecer no topo com uma média baseada em um único registro. "
        "O traço em Repetição Oficial indica que não há duas safras para comparar.")

    ult_ano = int(df.ano.max())
    linhas_pan = []
    for mun, d in df.groupby("municipio"):
        d = d.sort_values("ano")
        ult5 = d[d.ano > ult_ano - 5]
        difs = d[M.ALVO].diff().dropna()
        prod_med_kg = ult5[M.ALVO].mean()
        faturamento_bruto = (prod_med_kg / SACA_KG) * preco

        linhas_pan.append({
            "Município": disp(str(mun)),
            "prod_media": prod_med_kg * fator,
            "faturamento": faturamento_bruto,
            "area_ha": round(float(d.iloc[-1]["soy_area_ha"])),
            # Sem pelo menos duas safras não há diferença para medir. Antes isso
            # virava 0%, indistinguível de uma série que de fato varia — e o
            # município ia para o topo do ranking parecendo o mais confiável.
            # Texto pronto, não número: verificou-se que o NumberColumn desta
            # versão do Streamlit desenha nulo como a palavra "None" na célula,
            # com ou sem 'format'. Só o TextColumn deixa a célula limpa. Sem pelo
            # menos duas safras não há diferença entre safras para medir, e o
            # traço diz isso — antes virava 0%, indistinguível de uma série que
            # de fato varia, e o município subia ao topo parecendo confiável.
            "repeticao": (f"{(difs == 0).mean() * 100:.0f}%" if len(difs) else "—"),
            "safras": len(d),
        })

    # Arredonda no dado e deixa o Streamlit formatar pelo idioma do navegador,
    # para a coluna não destoar das vizinhas com ponto decimal.
    casas_pan = 0 if unidade == "kg/ha" else 1
    pan = pd.DataFrame(linhas_pan).sort_values("faturamento", ascending=False)
    pan["prod_media"] = pan["prod_media"].round(casas_pan)
    # Sem isso a coluna mostrava frações de centavo (6.204,163). Só não aparecia
    # antes porque o preço padrão era redondo e os produtos davam inteiros.
    pan["faturamento"] = pan["faturamento"].round(0)

    st.dataframe(
        pan,
        hide_index=True,
        width='stretch',
        column_config={
            "prod_media": st.column_config.NumberColumn(
                f"Média Recente ({ult_ano - 4}–{ult_ano}) [{unidade}]",
                format="localized"),
            "faturamento": st.column_config.NumberColumn(
                "Faturamento Bruto Est. (R$/ha)",
                format="localized"),
            "area_ha": st.column_config.NumberColumn(
                "Área Atual (ha)",
                format="localized"),
            "repeticao": st.column_config.TextColumn(
                "Repetição Oficial",
                help="Traço quando o município tem menos de duas safras: não há "
                     "diferença entre safras para medir."),
            "safras": st.column_config.NumberColumn("Total de Safras"),
        },
    )



# ==============================================================================
# ABA 4: TEMPO NA LAVOURA
# ==============================================================================
# A tela "Tempo" do aplicativo (Tempo.kt), no painel: as contas vêm de
# api_backend/tempo.py, porta das de TempoCalculo.kt, para os dois mostrarem a
# mesma janela de pulverização. A previsão serve às operações do dia e não
# entra na estimativa de produtividade.
@st.cache_data(ttl=1800, show_spinner=False)
def buscar_tempo(lat: float, lon: float, cod: str | None):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
    import avisos_inmet
    import tempo
    return tempo.previsao(lat, lon), avisos_inmet.avisos(lat, lon, cod)


if tela_atual == "🌦️ Tempo na lavoura":
    import importlib
    import ui.charts as graficos
    if not hasattr(graficos, "plot_janela_pulverizacao"):
        graficos = importlib.reload(graficos)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
    import tempo as T

    st.markdown(f"### 🌦️ Tempo na lavoura — {disp(municipio)}")
    linha = _muni[_muni.cod_ibge7 == _cod_por_nome.get(municipio)]
    if linha.empty:
        st.info("Este município não tem coordenadas na base; a previsão não pode ser consultada.")
    else:
        lat, lon = float(linha.latitude.iloc[0]), float(linha.longitude.iloc[0])
        with st.spinner("Consultando a previsão..."):
            dados, avisos = buscar_tempo(lat, lon, str(int(linha.cod_ibge7.iloc[0])))
        if not dados or "current" not in dados:
            st.warning("A previsão do tempo não respondeu agora. Tente de novo em alguns minutos.")
        else:
            cur, h, d = dados["current"], dados["hourly"], dados["daily"]
            agora = datetime.fromisoformat(cur["time"])

            for a in (avisos or {}).get("avisos", []):
                br = lambda t: (datetime.fromisoformat(t[:16].replace(" ", "T")).strftime("%d/%m %H:%M")
                                if t and len(t) >= 16 else (t or "?"))
                inicio, fim = br(a.get("inicio")), br(a.get("fim"))
                texto = (f"**Aviso do INMET: {a.get('evento')}** ({a.get('severidade')}), "
                         f"de {inicio} a {fim}.")
                if a.get("riscos"):
                    texto += "  \n" + " ".join(a["riscos"][:2])
                (st.error if (a.get("nivel") or 0) >= 3 else st.warning)(texto)

            vento2 = T.vento_a_2m(cur["wind_speed_10m"]) if cur.get("wind_speed_10m") is not None else None
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Agora", f"{cur['temperature_2m']:.0f} °C".replace(".", ","),
                      help=f"Sensação de {cur['apparent_temperature']:.0f} °C. "
                           f"{T.descricao_tempo(cur.get('weather_code'))}.")
            c2.metric("Umidade do ar", f"{cur['relative_humidity_2m']:.0f}%")
            c3.metric("Vento na lavoura",
                      f"{vento2:.0f} km/h {T.direcao_vento(cur.get('wind_direction_10m'))}" if vento2 is not None else "–",
                      help=f"Vento de {cur['wind_speed_10m']:.0f} km/h a 10 m, com rajadas de "
                           f"{cur.get('wind_gusts_10m') or 0:.0f} km/h, reduzido a 2 m pela FAO-56.")
            c4.metric("Chuva na última hora", f"{cur.get('precipitation') or 0:.1f} mm".replace(".", ","))
            info_popover(f"{T.descricao_tempo(cur.get('weather_code'))} · leitura de "
                       f"{agora.strftime('%d/%m/%Y %H:%M')} (hora local)")

            st.markdown("#### Janela de pulverização")
            horas = T.horas_de_pulverizacao(h, agora)
            if horas:
                primeira, janela = horas[0], T.proxima_janela(horas)
                cor = graficos.cor_nivel(primeira["nivel"], is_dark)
                st.markdown(f"Agora: <b style='color:{cor}'>{primeira['nivel']}</b>"
                            + (f" — {'; '.join(primeira['motivos'])}" if primeira["motivos"] else ""),
                            unsafe_allow_html=True)
                if janela:
                    ini, fim = janela
                    dia = "hoje" if ini.date() == agora.date() else (
                        "amanhã" if ini.date() == agora.date() + timedelta(days=1) else ini.strftime("%d/%m"))
                    st.markdown(f"**Próxima janela boa:** {dia}, das {ini:%H}h às {fim:%H}h.")
                else:
                    st.markdown(f"**Nenhuma janela boa de 2 horas ou mais nas próximas {len(horas)} horas.**")
                st.plotly_chart(graficos.plot_janela_pulverizacao(horas, is_dark=is_dark),
                                use_container_width=True, config={"displayModeBar": False})
                info_popover("Critérios da Embrapa Soja (Adegas e Gazziero, 2020): até 30 °C, umidade acima de "
                           "60%, vento de 3 a 8 km/h (até 10 km/h só com ponta antideriva) e sem chuva nas 2 "
                           "horas seguintes. O vento na lavoura é o de 10 m reduzido a 2 m de altura (FAO-56). "
                           "Passe o mouse numa hora para ver os números. Confira na bula o intervalo sem chuva "
                           "do produto e as condições no local antes de aplicar.")

            st.markdown("#### Próximos dias")
            hoje = agora.date()
            dias = []
            for i, t in enumerate(d["time"]):
                dia = date.fromisoformat(t)
                if dia < hoje:
                    continue
                pega = lambda k: (d.get(k) or [None] * len(d["time"]))[i]
                dias.append({
                    "Dia": "Hoje" if dia == hoje else
                    f"{('Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom')[dia.weekday()]} {dia:%d/%m}",
                    "Tempo": T.descricao_tempo(pega("weather_code")),
                    "Mín (°C)": pega("temperature_2m_min"), "Máx (°C)": pega("temperature_2m_max"),
                    "Chuva (mm)": pega("precipitation_sum"), "Chance de chuva (%)": pega("precipitation_probability_max"),
                    "Rajada (km/h)": pega("wind_gusts_10m_max"), "ET0 (mm)": pega("et0_fao_evapotranspiration"),
                    "UV": (f"{pega('uv_index_max'):.0f} ({T.categoria_uv(pega('uv_index_max'))})"
                           if pega("uv_index_max") is not None else "–"),
                })
            st.dataframe(pd.DataFrame(dias), hide_index=True, use_container_width=True,
                         column_config={c: st.column_config.NumberColumn(c, format="%.0f")
                                        for c in ("Mín (°C)", "Máx (°C)", "Chance de chuva (%)", "Rajada (km/h)")}
                         | {c: st.column_config.NumberColumn(c, format="%.1f") for c in ("Chuva (mm)", "ET0 (mm)")})

            st.markdown("#### Chuva e evapotranspiração")
            b = T.balanco_chuva(d, hoje)
            c1, c2, c3 = st.columns(3)
            c1.metric(f"Chuva nos últimos {b['dias_passados']} dias", f"{b['chuva_passada']:.0f} mm")
            c2.metric("Evapotranspiração no período", f"{b['et0_passada']:.0f} mm",
                      help="Evapotranspiração de referência (ET0, FAO-56): a água que uma cultura de "
                           "referência perderia. Quando passa da chuva, o solo vai secando.")
            c3.metric(f"Chuva prevista ({b['dias_previstos']} dias)", f"{b['chuva_prevista']:.0f} mm")
            st.plotly_chart(graficos.plot_chuva_et0(d, hoje, is_dark=is_dark), use_container_width=True,
                            config={"displayModeBar": False})

            info_popover("Previsão: Open-Meteo.com (CC BY 4.0), a partir de modelos meteorológicos, com cache "
                       "de meia hora. Avisos: INMET (alertas.inmet.gov.br). A previsão do tempo serve às "
                       "operações do dia a dia. Ela não entra na estimativa de produtividade, que usa o clima "
                       "observado das safras.")


# ==============================================================================
# ABA 5: JANELA DE PLANTIO
# ==============================================================================
# A tela "Janela de plantio" do aplicativo (Plantio.kt), no painel: o
# calendário de semeadura e o vazio sanitário da portaria da SDA/MAPA em uso,
# e o risco do ZARC por grupo de cultivar e solo. Os dados e as contas vêm de
# api_backend/plantio.py, os mesmos da API e do aplicativo.
if tela_atual == "🌱 Janela de plantio":
    import importlib
    import ui.charts as graficos
    if not hasattr(graficos, "plot_janela_plantio"):
        graficos = importlib.reload(graficos)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api_backend"))
    import plantio as P

    st.markdown(f"### 🌱 Janela de plantio — {disp(municipio)}")
    _cod = _cod_por_nome.get(municipio)
    _plantio = P.para_municipio(UF, int(_cod)) if _cod is not None else None
    if _plantio is None:
        st.info("A janela de plantio ainda não foi coletada para este estado (pesquisa/dados/plantio/).")
    else:
        hoje = date.today()
        cal, z = _plantio["calendario"], _plantio["zarc"]
        safra_ini = int(_plantio["safra"].split("/")[0])
        info_popover(f"Safra {_plantio['safra']}")

        st.markdown("#### Calendário de semeadura")
        semeadura = P.periodo((cal or {}).get("semeadura"))
        if cal is None or semeadura is None:
            st.info("A portaria do calendário de semeadura não põe este município em nenhuma região do "
                    "estado. Confira as datas com a agência de defesa agropecuária do estado.")
        else:
            st.markdown(f"**{P.frase_do_calendario(cal, hoje)}**")
            if cal.get("regiao"):
                info_popover(f"Região {cal['regiao']} do estado na portaria")
            vazio = P.periodo(cal.get("vazio"))
            if vazio:
                st.markdown(f"Vazio sanitário: {vazio[0]:%d/%m/%Y} a {vazio[1]:%d/%m/%Y}")
            st.markdown(f"Semeadura: {semeadura[0]:%d/%m/%Y} a {semeadura[1]:%d/%m/%Y}")
            if cal.get("observacao"):
                info_popover(cal["observacao"])
            info_popover(f"Fonte: [{cal['fonte']}]({cal['url']}), no Diário Oficial da União.")

        st.markdown("#### Risco climático (ZARC)")
        if z is None:
            st.info("O ZARC desta safra não indica o plantio de soja neste município.")
        else:
            ciclos = {c["codigo"]: c["nome"] for c in z["ciclos"]}
            solos = {s["codigo"]: s["nome"] for s in z["solos"]}
            c1, c2 = st.columns(2)
            ciclo = c1.radio("Grupo de cultivar", list(ciclos), format_func=ciclos.get, horizontal=True,
                             index=list(ciclos).index(21) if 21 in ciclos else 0, key="plantio_ciclo",
                             help="O grupo vem do ciclo da cultivar: o Grupo I é o mais curto e o Grupo III o "
                                  "mais longo. A portaria do ZARC lista as cultivares de cada grupo.")
            solo = c2.radio("Água disponível no solo", list(solos), format_func=solos.get, horizontal=True,
                            index=list(solos).index(13) if 13 in solos else 0, key="plantio_solo",
                            help="AD1 guarda menos água e AD6 guarda mais. A análise de solo ou o técnico "
                                 "dizem a classe da lavoura.")
            grupo, classe = ciclos[ciclo], solos[solo]
            riscos = (z.get("riscos") or {}).get(f"{ciclo}-{solo}")
            js = P.janelas(riscos, safra_ini) if riscos and len(riscos) == 36 else []
            risco = P.risco_no_dia(riscos, safra_ini, hoje) if riscos else 0
            if riscos is None:
                st.markdown(f"Sem janela indicada para {grupo} e {classe} neste município.")
            elif risco:
                cor = graficos.CORES_RISCO_ZARC[risco]
                # Os nomes vêm da tábua do ZARC, de fora do repositório: escapados
                # antes de entrar no HTML, como qualquer texto de fonte externa.
                st.markdown(f"<b style='color:{cor}'>ZARC hoje: risco de {risco}%</b> "
                            f"({escapa_html(grupo)}, {escapa_html(classe)})",
                            unsafe_allow_html=True)
            else:
                prox = P.proxima_janela(js, hoje)
                st.markdown(f"**{grupo}, {classe}: hoje fora da janela;** a próxima começa em "
                            f"{date.fromisoformat(prox['inicio']):%d/%m}, com risco de {prox['risco']}%."
                            if prox else f"**{grupo}, {classe}: a janela desta safra já terminou.**")
            st.plotly_chart(graficos.plot_janela_plantio(cal, js, safra_ini, hoje, is_dark=is_dark),
                            use_container_width=True, config={"displayModeBar": False})
            if js:
                linhas = []
                for j in js:
                    dentro = P.dentro_do_calendario(j, semeadura)
                    linhas.append({
                        "De": f"{date.fromisoformat(j['inicio']):%d/%m/%Y}",
                        "Até": f"{date.fromisoformat(j['fim']):%d/%m/%Y}",
                        "Risco": f"{j['risco']}%",
                        "Calendário de semeadura": "dentro" if dentro == j else
                        ("fora" if dentro is None else "parte fora")})
                st.dataframe(pd.DataFrame(linhas), hide_index=True, use_container_width=True)
            else:
                st.markdown("Nenhum decêndio indicado para este grupo e este solo.")
            info_popover("O risco é a chance de perder parte da lavoura por clima adverso, como seca na floração, "
                       f"segundo o ZARC. Fonte: {z.get('portaria') or 'portaria do ZARC'}"
                       f", [tábua de risco do Ministério da Agricultura]({z['url']}) (dados abertos, CC BY).")
        st.info("Fora do calendário de semeadura, plantar soja é proibido. Fora da janela do ZARC, é "
                "permitido, mas sem o Proagro e sem boa parte do crédito rural.")


with st.expander("Sobre a tecnologia e as fontes de dados", expanded=False):
    st.markdown(f'''
    **Plataforma de AgroInteligência Preditiva** — Solução metodológica baseada em inteligência artificial para previsão de produtividade de soja e monitoramento do agronegócio em {NOME_ESTADO}.

    ### Tratamento e Origem dos Dados:
    * **IBGE (PAM):** Base estrutural de dados oficiais de safra e área plantada histórica para a modelagem alvo.
    * **Google Earth Engine (GEE):** Plataforma primária de ETL satelital em larga escala.
      * *MODIS (MOD13Q1 / Terra)*: Séries temporais de Índices de Vegetação (NDVI, EVI).
      * *CHIRPS*: Malha meteorológica para mensuração de Precipitação e Volume de Chuva.
      * *ERA5-Land*: Banco climático de temperatura global para extração de Evapotranspiração Potencial e Balanço Hídrico.
    * **Projeto MapBiomas:** Extração de uso e cobertura do solo para os recortes estaduais disponíveis; a cobertura varia conforme a base de cada UF.

    ### Dados econômicos do simulador
''' + f'''{texto_conab_sobre(LEV_ESTADO, UF, NOME_ESTADO)[0]}''' + '''    * **Yahoo Finance (CBOT `ZS=F` e `BRL=X`):** contrato futuro de Chicago
      convertido para reais por saca de 60 kg, também exibido como comparação.
      É cotação de bolsa e fica acima do preço físico brasileiro.
    * **Open-Meteo e INMET (tela Tempo na lavoura):** previsão do tempo do
      Open-Meteo (CC BY 4.0), relida a cada meia hora, e avisos meteorológicos
      do INMET. A janela de pulverização segue a Embrapa Soja (Adegas e
      Gazziero, 2020), com as mesmas regras do aplicativo. Não entra na
      estimativa de produtividade.
''' + f'''    * **Ministério da Agricultura (tela Janela de plantio):**
      {fontes_do_plantio_md()}
{texto_conab_sobre(LEV_ESTADO, UF, NOME_ESTADO)[1]}\n''' + f'''    * **Valor da Terra Nua (Receita Federal):** {("A tabela do exercício 2026 cobre 13 dos 38 municípios paraenses; nos demais, o painel informa que não há valor oficial, em vez de estimar." if UF == "PA" else "O painel não dispõe de uma tabela municipal oficial de VTN para este estado e, por isso, não estima nem reutiliza valores do Pará.")} Quando disponível, é referência fiscal para o ITR, não preço de mercado; não entra no cálculo da margem.
    *Repositório Acadêmico:* [github.com/engsoft7/agrointeligencia](https://github.com/engsoft7/agrointeligencia)

    ---
    **AgroInteligência** | Plataforma de Inteligência Preditiva para Safra de Soja — {NOME_ESTADO}
    *Machine Learning · Sensoriamento Remoto · Análise de Viabilidade Comercial*
    
    Desenvolvido com Streamlit · Dados: IBGE · MODIS · CHIRPS · ERA5-Land · MapBiomas
    ''')


