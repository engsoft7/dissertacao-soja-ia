"""Testes da lógica operacional sem importar o servidor FastAPI ou carregar modelos."""
from pathlib import Path
from types import SimpleNamespace
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "software" / "api_backend"))

from operacao import RefreshGate, health_payload


def test_health_informa_prontidao_parcial_sem_expor_dados_internos():
    estados = [
        SimpleNamespace(uf="PA", nome="Pará"),
        SimpleNamespace(uf="MT", nome="Mato Grosso"),
    ]
    carregado = SimpleNamespace(last_year=2024, origem="cache da build")

    resultado = health_payload(estados, {"PA": carregado}, "PA", True, 123456)

    assert resultado == {
        "status": "ready",
        "model_loaded": True,
        "estados_prontos": 1,
        "estados_disponiveis": 2,
        "estados": [
            {"uf": "PA", "carregado": True, "ano_referencia": 2024, "origem": "cache da build"},
            {"uf": "MT", "carregado": False, "ano_referencia": None, "origem": None},
        ],
        "timestamp": 123456,
    }
    assert not any("path" in chave.lower() or "secret" in chave.lower()
                   for chave in resultado)


def test_health_fica_degraded_quando_estado_padrao_nao_esta_pronto():
    resultado = health_payload(
        [SimpleNamespace(uf="PA", nome="Pará")], {}, "PA", False, 123456
    )

    assert resultado["status"] == "degraded"
    assert resultado["model_loaded"] is False
    assert resultado["estados_prontos"] == 0


def test_refresh_gate_impede_threads_concorrentes():
    gate = RefreshGate()
    iniciadas = []

    assert gate.start(lambda: iniciadas.append("primeira")) is True
    assert gate.start(lambda: iniciadas.append("segunda")) is False
    assert iniciadas == ["primeira"]

    gate.finish()
    assert gate.start(lambda: iniciadas.append("terceira")) is True
    assert iniciadas == ["primeira", "terceira"]


def test_refresh_gate_libera_trava_se_o_inicio_falhar():
    gate = RefreshGate()

    def falha():
        raise RuntimeError("não iniciou")

    try:
        gate.start(falha)
    except RuntimeError:
        pass
    else:
        raise AssertionError("A falha de inicialização deveria ser propagada")

    assert gate.start(lambda: None) is True
