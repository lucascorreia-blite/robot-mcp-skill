"""Disparo e status da análise estrutural."""
from __future__ import annotations

import time
from typing import Literal

from ..robot import get_robot, retry_on_busy


def run_analysis(
    analysis_type: Literal["static", "modal"] = "static",
    timeout_s: float = 120.0,
) -> dict:
    """Roda a análise e bloqueia até terminar (ou timeout).

    Args:
        analysis_type: 'static' (linear estática — default) ou 'modal'.
            Em v0.1 apenas 'static' é totalmente testada.
        timeout_s: Tempo máximo de espera pelo solver (default 120 s).
    """
    r = get_robot()
    engine = r.project.CalcEngine
    ok = retry_on_busy(lambda: engine.Calculate())
    # Polling do status — a chamada pode voltar antes de IsCalculated atualizar
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if bool(r.results.Calculated):
            break
        time.sleep(0.2)
    calculated = bool(r.results.Calculated)
    return {
        "status": "ok" if calculated else "timeout",
        "calculated": calculated,
        "returned": bool(ok),
        "analysis_type": analysis_type,
    }


def analysis_status() -> dict:
    """Retorna se o modelo está calculado no momento."""
    r = get_robot()
    return {"calculated": bool(r.results.Calculated)}
