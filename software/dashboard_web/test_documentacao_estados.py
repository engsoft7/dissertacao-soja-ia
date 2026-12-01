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
    texto = " ".join(documentacao.lower().split())
    assert "mapa do estado selecionado" in texto
    assert "praça definida para o estado" in texto
    assert "preço conab de fallback" in texto
    assert "agrolink" in texto
    assert "média do próprio estado" in texto
    assert "38 municípios" not in texto
    assert "1.579/2026" not in texto

def test_pracas_conab_e_valores_economicos_por_estado():
    """Cada UF usa a praça documentada, sem herdar preço/custo do Pará."""
    esperadas = {
        "MT": {"SORRISO-MT", "PRIMAVERA DO LESTE-MT"},
        "MA": {"BALSAS-MA"},
        "TO": {"PEDRO AFONSO-TO"},
        "RO": {"SORRISO-MT"},
    }
    for uf, pracas in esperadas.items():
        estado = estados.ESTADOS[uf]
        assert {p[0] for p in estado.pracas_conab} == pracas
        praca_csv, rotulo = estados.praca_conab(estado, None)
        lev = estados.levantamento_da_praca(
            praca_csv, rotulo, "MAR-2026", "março de 2026")
        assert lev["praca_csv"] == praca_csv
        assert lev["praca"] == rotulo
        assert lev["preco_recebido_saca"] > 0
        assert lev["custo_operacional_saca"] > 0
        assert lev["custo_operacional_ha"] > 0
        if uf == "RO":
            assert lev["praca"] == "Sorriso (MT)"
        else:
            assert lev["praca"].endswith(f"({uf})")

