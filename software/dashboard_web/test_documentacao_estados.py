"""Regressão documental: a interface e a documentação devem cobrir os UFs da API."""
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "software" / "api_backend"))
import estados


def test_dashboard_documenta_todos_os_estados_disponiveis_no_produto():
    """Evita que a documentação do painel fique atrás da API."""
    documentacao = (RAIZ / "software" / "dashboard_web" / "README.md").read_text(
        encoding="utf-8"
    )
    nomes = {e.nome for e in estados.ESTADOS.values()}
    assert nomes == {"Pará", "Mato Grosso", "Maranhão", "Tocantins", "Rondônia"}
    ausentes = sorted(nome for nome in nomes if nome not in documentacao)
    assert not ausentes, f"Estados da API ausentes na documentação do painel: {ausentes}"
    texto = documentacao.lower()
    assert "mapa do estado selecionado" in texto
    assert "praça conab definida para o estado" in texto
    assert "média do próprio estado" in texto
    assert "38 municípios" not in texto
    assert "1.579/2026" not in texto
