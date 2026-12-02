"""Os outros estados na API (estados.py): mesmas rotas, com ?uf=, e o Pará sem mudar.

Precisa da API inteira (FastAPI, scikit-learn, folium): o job de testes do
Python não a instala, e o teste fica de fora lá; roda onde ela está instalada.
"""
import time

import pytest

import estados


def test_ping_suporta_get_e_head():
    pytest.importorskip("fastapi")
    import api
    metodos = set().union(*(
        set(getattr(rota, "methods", set()))
        for rota in api.app.routes
        if getattr(rota, "path", None) == "/api/ping"
    ))
    assert {"GET", "HEAD"} <= metodos

def test_custo_da_conab_por_praca():
    lev = estados.levantamento_da_praca("SORRISO-MT", "Sorriso (MT)", "MAR-2026", "março de 2026")
    # 72,46 + 11,20 = 83,66/sc; 3.600 kg/ha são 60 sc/ha.
    assert lev["custo_operacional_saca"] == pytest.approx(83.66)
    assert lev["custo_operacional_ha"] == pytest.approx(83.66 * 60)
    assert lev["preco_recebido_saca"] == pytest.approx(103.9)
    balsas = estados.levantamento_da_praca("BALSAS-MA", "Balsas (MA)", "MAR-2026", "março de 2026")
    assert balsas["produtividade_referencia_sc_ha"] == pytest.approx(52.0)


def test_praca_mais_perto_da_sede():
    mt = estados.ESTADOS["MT"]
    assert estados.praca_conab(mt, (-13.0, -55.9))[1] == "Sorriso (MT)"           # Lucas do Rio Verde
    assert estados.praca_conab(mt, (-15.9, -54.9))[1] == "Primavera do Leste (MT)"  # Campo Verde
    assert estados.praca_conab(estados.ESTADOS["PA"], (-3.0, -47.0)) is None
    assert estados.estado(None).uf == "PA" and estados.estado("mt").uf == "MT" and estados.estado("SP") is None


@pytest.fixture(scope="module")
def cliente():
    pytest.importorskip("fastapi")
    pytest.importorskip("sklearn")
    pytest.importorskip("folium")
    import requests
    from fastapi.testclient import TestClient

    original = requests.get
    requests.get = lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError("sem rede no teste"))
    import api
    with TestClient(api.app) as c:
        for _ in range(300):
            if all(e["carregado"] for e in c.get("/api/estados").json()["estados"]):
                break
            time.sleep(1)
        yield c
    requests.get = original


def test_tocantins_e_rondonia(cliente):
    """Tocantins usa o levantamento de Pedro Afonso, do próprio estado e o mesmo do
    Pará, com o custo aberto por item; Rondônia, sem praça de custo na CONAB, a
    mais perto, Sorriso (MT)."""
    e = {x["uf"]: x for x in cliente.get("/api/estados").json()["estados"]}
    assert {"TO", "RO"} <= set(e) and e["TO"]["municipios"] > 50
    assert all(x["origem"] in ("cache da build", "treinado na subida") for x in e.values())
    to = cliente.get("/api/financas/Porto Nacional", params={"uf": "TO"}).json()
    pa = cliente.get("/api/financas/Paragominas").json()
    assert to["uf"] == "TO" and to["fonte_preco"].startswith("CONAB, Pedro Afonso")
    assert to["custo_ha"] == pa["custo_ha"] and to["custo_area_ha"] == pa["custo_area_ha"] is not None
    ro = cliente.get("/api/financas/Vilhena", params={"uf": "RO"}).json()
    assert ro["fonte_preco"].startswith("CONAB, Sorriso") and ro["custo_area_ha"] is None
    p = cliente.get("/api/previsao/Vilhena", params={"uf": "RO"}).json()
    assert p["uf"] == "RO" and p["validacao"]["municipios"] > 30
    assert cliente.get("/api/mercado", params={"uf": "TO"}).json()["conab_fonte"].startswith("CONAB, Pedro Afonso")
    assert estados.ESTADOS["TO"].no == "no Tocantins" and estados.ESTADOS["RO"].do == "de Rondônia"


def test_estados_e_municipios(cliente):
    e = {x["uf"]: x for x in cliente.get("/api/estados").json()["estados"]}
    assert set(e) >= {"PA", "MT", "MA"} and e["MT"]["municipios"] > 100
    assert "uf" not in cliente.get("/api/municipios").json()        # o aplicativo antigo recebe o mesmo de antes
    mt = cliente.get("/api/municipios", params={"uf": "MT", "com_sedes": True}).json()
    assert "Sorriso" in mt["municipios"] and mt["uf"] == "MT"
    sorriso = next(s for s in mt["sedes"] if s["nome"] == "Sorriso")
    assert sorriso["cod_ibge7"] == 5107925 and -13 < sorriso["latitude"] < -12
    assert cliente.get("/api/municipios", params={"uf": "SP"}).status_code == 404


def test_previsao_financas_simulacao_e_mapa(cliente):
    p = cliente.get("/api/previsao/Sorriso", params={"uf": "MT"}).json()
    assert p["uf"] == "MT" and p["validacao"]["municipios"] > 100
    futuras = [h for h in p["historico"] if h["rendimento_real"] == 0]
    assert len(futuras) == 3 and all(2500 < h["rendimento_predito"] < 5000 for h in futuras)
    assert cliente.get("/api/previsao/Sorriso").status_code == 404   # sem estado, só o Pará
    f = cliente.get("/api/financas/Sorriso", params={"uf": "MT"}).json()
    assert f["fonte_preco"].startswith("CONAB, Sorriso (MT)") and f["custo_ha"] == pytest.approx(83.66 * 60)
    assert cliente.get("/api/financas/Balsas", params={"uf": "MA"}).json()["fonte_preco"].startswith("CONAB, Balsas")
    s = cliente.post("/api/simulacao", json={"municipio": "Balsas", "uf": "MA", "precip_factor": 0.8,
                                             "temp_offset": 1.0, "ano": 2027}).json()
    assert s["ano"] == 2027 and s["estimativa_kg_ha"] > 0
    html = cliente.get("/api/mapa/render", params={"uf": "MT", "municipio": "Sorriso"}).text
    assert "leaflet" in html.lower() and "Sorriso" in html
    m = cliente.get("/api/mercado", params={"uf": "MA"}).json()
    assert m["uf"] == "MA" and m["para"] is None and m["conab_fonte"].startswith("CONAB, Balsas")
    # A média do mês da CONAB é a do próprio estado (nula enquanto a coleta não a tiver).
    assert m["conab_mensal"] is None or m["conab_mensal"]["uf"] == "MA"
    assert isinstance(m["conab_semanal_regional"], list)
    assert all(x["uf"] == "MA" and len(x["cod_ibge_regiao"]) == 6 for x in m["conab_semanal_regional"])
    pa = cliente.get("/api/mercado").json()
    assert pa["conab_mensal"] is None or pa["conab_mensal"]["uf"] == "PA"
    assert isinstance(pa["conab_semanal_regional"], list)
    assert all(x["uf"] == "PA" and len(x["cod_ibge_regiao"]) == 6 for x in pa["conab_semanal_regional"])


def test_textos_da_praca_em_reais():
    t = estados.levantamento_da_praca("SORRISO-MT", "Sorriso (MT)", "MAR-2026", "março de 2026")["textos"]
    assert "R$ 83,66/sc, convertido para R$ 5.019,60/ha" in t["nota_custo"]
    assert "(3.600 kg/ha, 60 sc/ha)" in t["nota_custo"]
    assert t["nota_preco"].startswith("R$ 103,90/sc")
    assert estados.ESTADOS["MT"].no == "em Mato Grosso" and estados.ESTADOS["MA"].do == "do Maranhão"


def test_cenario_sai_do_que_a_base_mostra(cliente):
    """Menos chuva não dá mais soja: o cenário é o efeito medido, e só o que tem IC95 sem o zero."""
    def sim(municipio, uf, chuva, temp):
        corpo = {"municipio": municipio, "precip_factor": chuva, "temp_offset": temp, "ano": 2027}
        if uf:
            corpo["uf"] = uf
        return cliente.post("/api/simulacao", json=corpo).json()

    seca = sim("Balsas", "MA", 0.8, 0.0)
    chuvosa = sim("Balsas", "MA", 1.2, 0.0)
    assert seca["associacao"]["chuva"]["vale"]
    assert seca["delta_kg_ha"] < 0 < chuvosa["delta_kg_ha"]
    # No Pará, nem chuva nem temperatura mostram efeito claro: o cenário não move.
    pa = sim("Paragominas", None, 0.8, 1.0)
    assert pa["delta_kg_ha"] == 0 and not pa["associacao"]["chuva"]["vale"]
    # Fora da faixa observada, preso ao limite e marcado.
    assert "precip_total" in sim("Balsas", "MA", 0.5, 0.0)["fora_da_faixa"]
    assert sim("Balsas", "MA", 0.5, 0.0)["delta_kg_ha"] == pytest.approx(
        seca["associacao"]["chuva"]["kg_ha"] * seca["associacao"]["chuva"]["faixa"][0])


def test_cache_do_estado(tmp_path, monkeypatch):
    """prepara_estados.py grava o estado pronto; a subida lê o arquivo e dá o mesmo
    modelo e os mesmos históricos; com outra base, treina de novo."""
    pytest.importorskip("fastapi")
    pytest.importorskip("sklearn")
    pytest.importorskip("folium")
    import api

    monkeypatch.setattr(api, "CACHE_ESTADOS", tmp_path)
    ro = estados.ESTADOS["RO"]
    preparado = api.prepara_estado(ro)
    assert (tmp_path / "RO.joblib").exists()
    assert len(preparado.historicos) == preparado.df["municipio"].nunique()

    # A assinatura do cache precisa mudar quando muda qualquer hiperparâmetro.
    assinatura = api._assinatura_do_estado(ro)
    max_iter_original = api.M.HIPERPARAMETROS["max_iter"]
    try:
        api.M.HIPERPARAMETROS["max_iter"] = max_iter_original + 1
        assert api._assinatura_do_estado(ro) != assinatura
    finally:
        api.M.HIPERPARAMETROS["max_iter"] = max_iter_original

    carregado = api.carrega_estado(ro)
    assert carregado.origem == "cache da build"
    assert carregado.metricas == preparado.metricas and carregado.last_year == preparado.last_year
    municipio = next(iter(preparado.historicos))
    assert carregado.historicos[municipio] == preparado.historicos[municipio]
    assert carregado.estimador.estimar(municipio, 2027) == preparado.estimador.estimar(municipio, 2027)

    monkeypatch.setattr(api, "CACHE_VERSAO", 999)  # como uma base ou biblioteca diferente
    treinado = api.carrega_estado(ro)
    assert not treinado.historicos and treinado.origem == "treinado na subida"


def test_janela_de_plantio_pela_rota(cliente):
    """A rota acha o código do IBGE pelo nome e devolve a região certa; sem os
    arquivos da coleta, responde 503 em vez de inventar datas."""
    import plantio
    # A documentação da rota não escreve a portaria pelo número: a coleta troca
    # de portaria sozinha, e quem diz qual é a em uso é a resposta.
    descricao = cliente.get("/openapi.json").json()["paths"]["/api/plantio/{municipio}"]["get"]["description"]
    assert "portaria da SDA/MAPA em uso" in " ".join(descricao.split()) and "nº" not in descricao
    r = cliente.get("/api/plantio/Sorriso", params={"uf": "MT"})
    if plantio.carrega() is None:
        assert r.status_code == 503
        return
    d = r.json()
    assert d["municipio"] == "Sorriso" and d["uf"] == "MT" and d["calendario"]["regiao"] is None
    assert d["calendario"]["semeadura"] == plantio.carrega()["calendario"]["estados"]["MT"][0]["semeadura"]
    assert cliente.get("/api/plantio/Atlantida").status_code == 404
    # As datas e as regiões da Portaria nº 1.579/2026, enquanto ela é a em uso; a
    # coleta troca de portaria sozinha, e estes testes não podem travar a troca.
    if not d["calendario"]["fonte"].startswith("Portaria SDA/MAPA nº 1.579,"):
        return
    assert d["calendario"]["semeadura"] == ["2026-09-07", "2027-01-07"]
    pa = cliente.get("/api/plantio/Paragominas").json()
    assert pa["uf"] == "PA" and pa["calendario"]["regiao"] == "II"
    altamira = cliente.get("/api/plantio/Altamira", headers={"Accept-Language": "en-US,en;q=0.9"}).json()
    assert altamira["calendario"]["observacao"].startswith("The districts of")
    assert cliente.get("/api/plantio/Altamira").json()["calendario"]["observacao"].startswith("Os distritos de")


def test_frases_no_idioma_do_pedido(cliente):
    """O app em inglês manda Accept-Language; ?lang=en serve no navegador. Sem
    nenhum dos dois, as frases continuam em português."""
    pt = cliente.get("/api/financas/Paragominas").json()
    en = cliente.get("/api/financas/Paragominas", headers={"Accept-Language": "en-US"}).json()
    assert pt["fonte_preco"].startswith("CONAB, Pedro Afonso") and "/sc é" in pt["nota_preco"]
    assert en["fonte_preco"].startswith("CONAB, Pedro Afonso") and "/bag is" in en["nota_preco"]
    assert en["soja_preco_saca"] == pt["soja_preco_saca"] and en["custo_ha"] == pt["custo_ha"]
    assert (en["aviso_preco"] is None) == (pt["aviso_preco"] is None)
    mt = cliente.get("/api/financas/Sorriso", params={"uf": "MT", "lang": "en"}).json()
    assert mt["nota_preco"].endswith("Reference scenario, not a price forecast.")
    kpis = cliente.get("/api/kpis_economia", params={"lang": "en"}).json()
    assert "/bag is" in kpis["nota_preco"]
    mapa_en = cliente.get("/api/mapa/render", params={"municipio": "Paragominas"},
                          headers={"Accept-Language": "en"}).text
    assert "YIELD (KG/HA)" in mapa_en
    assert "PRODUTIVIDADE (KG/HA)" in cliente.get("/api/mapa/render", params={"municipio": "Paragominas"}).text
