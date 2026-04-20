"""Inspeção global e limpeza da estrutura."""
from __future__ import annotations

from ..robot import get_robot, iter_collection


def structure_summary() -> dict:
    """Resumo: contagens, bbox em metros, status de cálculo."""
    r = get_robot()
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for node in iter_collection(r.nodes):
        xs.append(float(node.X))
        ys.append(float(node.Y))
        zs.append(float(node.Z))
    bbox = None
    if xs:
        bbox = {
            "min": [min(xs), min(ys), min(zs)],
            "max": [max(xs), max(ys), max(zs)],
        }
    return {
        "nodes_count": int(r.nodes.Count),
        "bars_count": int(r.bars.Count),
        "panels_count": int(r.objects.Count),
        "cases_count": int(r.cases.Count),
        "bbox_m": bbox,
        "calculated": bool(r.results.Calculated),
    }


def clear_structure(confirm: bool = False) -> dict:
    """Apaga todos os nós, barras, painéis e casos de carga.

    Ação destrutiva — exige `confirm=True`.
    """
    if not confirm:
        raise ValueError(
            "Operação destrutiva: passe confirm=True para executar."
        )
    r = get_robot()
    r.structure.Clear()
    return {"status": "ok"}
