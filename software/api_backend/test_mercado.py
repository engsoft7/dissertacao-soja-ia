# -*- coding: utf-8 -*-
"""Testes da conversão da cotação de Chicago para reais por saca.

Rode com:  python -m pytest software -q
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mercado  # noqa: E402


def resposta(ts, closes, opens=None, preco=None, atraso=None):
    opens = opens or closes
    meta = {"regularMarketPrice": preco if preco is not None else closes[-1]}
    if atraso is not None:
        meta["exchangeDataDelayedBy"] = atraso
    return {"chart": {"result": [{"timestamp": ts, "meta": meta, "indicators": {"quote": [
        {"open": opens, "high": closes, "low": closes, "close": closes}]}}]}}


def test_converte_centavos_por_bushel_em_reais_por_saca():
    # 1000 centavos/bushel = US$ 10,00/bu; x 2,20462 bu/saca x R$ 5,00/US$
    v = mercado.velas_em_reais(resposta([100], [1000.0]), resposta([100], [5.0]))
    assert v[0]["c"] == pytest.approx(10 * 60 / 27.2155 * 5, abs=0.01)


def test_cada_vela_usa_o_cambio_do_seu_instante():
    """Se o dólar sobe no período e a soja fica parada, o preço em reais sobe
    junto, e a vela anterior não pode ser recalculada com o câmbio novo."""
    soja = resposta([100, 200], [1000.0, 1000.0])
    cambio = resposta([90, 190], [5.0, 6.0])
    v = mercado.velas_em_reais(soja, cambio)
    assert v[1]["c"] / v[0]["c"] == pytest.approx(6 / 5, rel=1e-4)   # velas em centavos


def test_minuto_sem_negocio_e_descartado():
    v = mercado.velas_em_reais(resposta([100, 200, 300], [1000.0, None, 1010.0]),
                               resposta([100], [5.0]))
    assert [x["t"] for x in v] == [100, 300]


def test_sem_serie_de_cambio_usa_a_ultima_cotacao_do_dolar():
    cambio = {"chart": {"result": [{"timestamp": [], "meta": {"regularMarketPrice": 5.0},
                                    "indicators": {"quote": [{}]}}]}}
    v = mercado.velas_em_reais(resposta([100], [1000.0]), cambio)
    assert v and v[0]["c"] > 0


def test_resumo_declara_atraso_e_variacao_do_periodo():
    r = mercado.resumo(resposta([100, 200], [1000.0, 1100.0], atraso=10),
                       resposta([100], [5.0]), "1d")
    assert r["atraso_min"] == 10
    assert r["variacao_periodo_pct"] == pytest.approx(10.0, abs=0.01)
    assert r["intervalo"] == "15m"


def test_1d_no_fim_de_semana_mostra_o_ultimo_pregao():
    """Sexta das 19h de quinta às 13h20, fim de semana sem negócio: no domingo,
    o 1D é o pregão de sexta, e não um dia vazio."""
    h = 3600
    quinta = [0, 900, 1800]                                # pregão de quinta
    sexta = [10 * h + 900 * i for i in range(10)]          # depois da pausa diária (5h40)
    soja = resposta(quinta + sexta, [1000.0] * 3 + [1000.0] * 9 + [1030.0])
    r = mercado.resumo(soja, resposta([0], [5.0]), "1d")
    assert [v["t"] for v in r["velas"]] == sexta
    assert r["variacao_periodo_pct"] == pytest.approx(3.0, abs=0.01)


def test_1d_com_pregao_recem_aberto_junta_o_anterior():
    """Às 22h de Belém o pregão noturno tem uma vela: o 1D mostra o pregão do
    dia junto com ela, e não uma vela só ocupando o gráfico inteiro."""
    h = 3600
    dia = [900 * i for i in range(20)]
    noite = [dia[-1] + 6 * h]
    velas = [{"t": t} for t in dia + noite]
    assert [v["t"] for v in mercado.ultimo_pregao(velas)] == dia + noite
    # Com o pregão já andando, volta a ser só ele.
    noite_cheia = [noite[0] + 900 * i for i in range(12)]
    velas = [{"t": t} for t in dia + noite_cheia]
    assert [v["t"] for v in mercado.ultimo_pregao(velas)] == noite_cheia


def test_minutos_sem_negocio_nao_partem_o_pregao():
    assert len(mercado.ultimo_pregao([{"t": t} for t in (0, 900, 900 + 2 * 3600)])) == 3


def test_fonte_fora_do_ar_nao_vira_cotacao(monkeypatch):
    mercado._cache.clear()

    def falha(*a, **k):
        raise ConnectionError("sem rede")

    monkeypatch.setattr(mercado, "_baixa", falha)
    assert mercado.cotacao("5d") is None


def test_periodo_desconhecido_e_recusado():
    with pytest.raises(ValueError):
        mercado.cotacao("10y")


def test_cada_periodo_cabe_numa_tela_de_celular():
    """Velas por período, no pregão da CBOT (cerca de 13 h por dia útil):
    entre 20 e 80, para cada vela ter largura legível."""
    minutos = {"15m": 15, "60m": 60}
    pregao_min = 13 * 60
    assert 20 <= pregao_min / minutos[mercado.PERIODOS["1d"]] <= 80
    assert 20 <= 5 * pregao_min / minutos[mercado.PERIODOS["5d"]] <= 80
    assert mercado.PERIODOS["1mo"] == "1d"    # cerca de 22 pregões
    assert mercado.PERIODOS["6mo"] == "1wk"   # cerca de 26 semanas


class _Resposta:
    def __init__(self, status, corpo=None):
        self.status_code, self._corpo = status, corpo

    def raise_for_status(self):
        if self.status_code >= 400:
            raise mercado.requests.HTTPError(f"{self.status_code} Client Error")

    def json(self):
        return self._corpo


def test_servidor_recusado_tenta_o_outro(monkeypatch):
    """Com o query1 recusando (429), a cotação vem do query2."""
    pedidos = []
    grafico = resposta([0], [1000.0])

    def get(url, **k):
        pedidos.append(url)
        return _Resposta(429) if "query1" in url else _Resposta(200, grafico)

    monkeypatch.setattr(mercado.requests, "get", get)
    assert mercado._baixa("ZS=F", "1d") == grafico
    assert [u.split("/")[2] for u in pedidos] == list(mercado.SERVIDORES)


def test_resposta_sem_grafico_tenta_o_outro(monkeypatch):
    grafico = resposta([0], [1000.0])
    vazia = {"chart": {"result": None, "error": {"code": "Not Found"}}}

    def get(url, **k):
        return _Resposta(200, vazia if "query1" in url else grafico)

    monkeypatch.setattr(mercado.requests, "get", get)
    assert mercado._baixa("ZS=F", "5d") == grafico


def test_todos_os_servidores_recusando_vira_indisponivel(monkeypatch):
    mercado._cache.clear()
    monkeypatch.setattr(mercado.requests, "get", lambda url, **k: _Resposta(429))
    with pytest.raises(mercado.requests.HTTPError):
        mercado._baixa("ZS=F", "1d")
    assert mercado.cotacao("1d") is None


def test_pedido_vai_com_cabecalhos_de_navegador(monkeypatch):
    vistos = {}

    def get(url, headers=None, **k):
        vistos.update(headers or {})
        return _Resposta(200, resposta([0], [1000.0]))

    monkeypatch.setattr(mercado.requests, "get", get)
    mercado._baixa("BRL=X", "1mo")
    assert "Chrome/" in vistos["User-Agent"] and vistos["Accept"].startswith("application/json")


def test_painel_sem_yahoo_nao_mostra_chicago_inventado(monkeypatch):
    """Sem resposta do Yahoo, get_financas devolve Chicago vazio, e não R$ 120."""
    import financas

    def falha(*a, **k):
        raise mercado.requests.HTTPError("429 Client Error")

    monkeypatch.setattr(mercado, "grafico", falha)
    assert financas.get_financas("Paragominas")["soja_preco_cbot_saca"] is None


def test_painel_converte_chicago_como_a_cotacao(monkeypatch):
    import financas
    precos = {"ZS=F": 1000.0, "BRL=X": 5.0}
    monkeypatch.setattr(mercado, "grafico",
                        lambda s, *a, **k: resposta([0], [precos[s]], preco=precos[s]))
    esperado = round(10.0 * mercado.BUSHELS_POR_SACA * 5.0, 2)
    assert financas.get_financas("Paragominas")["soja_preco_cbot_saca"] == esperado
