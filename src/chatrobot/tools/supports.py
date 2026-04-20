"""Labels de apoio (restrições nodais)."""
from __future__ import annotations

from win32com.client import constants

from ..registry import LT_SUPPORT, list_support_names
from ..robot import get_robot, iter_collection, retry_on_busy


def create_support_label(
    name: str,
    ux: bool = True,
    uy: bool = True,
    uz: bool = True,
    rx: bool = True,
    ry: bool = True,
    rz: bool = True,
) -> dict:
    """Cria um label de apoio com as restrições indicadas.

    Passe True para bloquear o grau de liberdade, False para liberar.
    Atalhos típicos:
    - Engaste: tudo True (default)
    - Rótula: ux=uy=uz=True, rx=ry=rz=False
    - Rolete (em X): apenas uz=True

    Args:
        name: Identificador do label. Ex.: "fixed", "pinned".
        ux, uy, uz: Translações bloqueadas (True = fixa).
        rx, ry, rz: Rotações bloqueadas (True = fixa).
    """
    r = get_robot()
    lbl = retry_on_busy(
        lambda: r.labels.Create(getattr(constants, LT_SUPPORT), name)
    )
    data = lbl.Data
    data.UX = bool(ux)
    data.UY = bool(uy)
    data.UZ = bool(uz)
    data.RX = bool(rx)
    data.RY = bool(ry)
    data.RZ = bool(rz)
    r.labels.Store(lbl)
    return {
        "status": "ok",
        "name": name,
        "ux": ux, "uy": uy, "uz": uz,
        "rx": rx, "ry": ry, "rz": rz,
    }


def list_supports() -> dict:
    """Lista labels de apoio e os nós onde estão aplicados."""
    r = get_robot()
    names = list_support_names()
    # Agrupa nós por label de apoio atribuído
    assignments: dict[str, list[int]] = {n: [] for n in names}
    for node in iter_collection(r.nodes):
        try:
            has = bool(node.HasLabel(getattr(constants, LT_SUPPORT)))
        except Exception:
            has = False
        if not has:
            continue
        try:
            lbl_name = node.GetLabelName(getattr(constants, LT_SUPPORT))
            if lbl_name in assignments:
                assignments[lbl_name].append(int(node.Number))
        except Exception:
            continue
    return {"supports": [
        {"name": n, "nodes": assignments.get(n, [])} for n in names
    ]}
