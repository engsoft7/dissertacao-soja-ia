"""Lógica operacional pura da API, testável sem carregar o servidor/modelos."""
from __future__ import annotations

from threading import Lock
from typing import Callable, Iterable, Mapping, Any


class RefreshGate:
    """Impede que várias requisições disparem a mesma atualização em paralelo."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._active = False

    def start(self, launch: Callable[[], None]) -> bool:
        with self._lock:
            if self._active:
                return False
            self._active = True
        try:
            launch()
        except Exception:
            self.finish()
            raise
        return True

    def finish(self) -> None:
        with self._lock:
            self._active = False


def health_payload(
    disponiveis: Iterable[Any],
    carregados: Mapping[str, Any],
    uf_padrao: str,
    model_loaded: bool,
    timestamp: int,
) -> dict:
    """Monta um resumo de prontidão sem expor caminhos ou configurações privadas."""
    estados = []
    for estado in disponiveis:
        ce = carregados.get(estado.uf)
        estados.append({
            "uf": estado.uf,
            "carregado": ce is not None,
            "ano_referencia": int(ce.last_year) if ce is not None else None,
            "origem": getattr(ce, "origem", None) if ce is not None else None,
        })
    prontos = sum(1 for item in estados if item["carregado"])
    padrao_pronto = carregados.get(uf_padrao) is not None
    return {
        "status": "ready" if padrao_pronto else "degraded",
        "model_loaded": bool(model_loaded),
        "estados_prontos": prontos,
        "estados_disponiveis": len(estados),
        "estados": estados,
        "timestamp": int(timestamp),
    }
