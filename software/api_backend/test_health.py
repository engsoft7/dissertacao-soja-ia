"""Testes unitários do endpoint operacional da API."""
from pathlib import Path
from types import SimpleNamespace
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "software" / "api_backend"))

import api


def test_health_informa_prontidao_parcial_sem_expor_dados_internos(monkeypatch):
    estados = [
        SimpleNamespace(uf="PA", nome="Pará"),
        SimpleNamespace(uf="MT", nome="Mato Grosso"),
    ]
    carregado = SimpleNamespace(last_year=2024, origem="cache da build")
    monkeypatch.setattr(api.estados, "disponiveis", lambda: estados)
    monkeypatch.setattr(api.AppState, "estados", {"PA": carregado})
    monkeypatch.setattr(api.AppState, "df", object())

    resultado = api.health()

    assert resultado["status"] == "ready"
    assert resultado["model_loaded"] is True
    assert resultado["estados_prontos"] == 1
    assert resultado["estados_disponiveis"] == 2
    assert resultado["estados"] == [
        {"uf": "PA", "carregado": True, "ano_referencia": 2024, "origem": "cache da build"},
        {"uf": "MT", "carregado": False, "ano_referencia": None, "origem": None},
    ]
    assert "timestamp" in resultado
    assert not any("path" in chave.lower() or "secret" in chave.lower()
                   for chave in resultado)


def test_health_fica_degraded_quando_estado_padrao_nao_esta_pronto(monkeypatch):
    monkeypatch.setattr(
        api.estados, "disponiveis",
        lambda: [SimpleNamespace(uf="PA", nome="Pará")],
    )
    monkeypatch.setattr(api.AppState, "estados", {})
    monkeypatch.setattr(api.AppState, "df", None)

    resultado = api.health()

    assert resultado["status"] == "degraded"
    assert resultado["model_loaded"] is False
    assert resultado["estados_prontos"] == 0
