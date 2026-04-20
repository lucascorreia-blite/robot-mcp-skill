"""Controle básico de viewport do Robot."""
from __future__ import annotations

from typing import Literal

from win32com.client import constants

from ..registry import case_number
from ..robot import get_robot, retry_on_busy

_VIEWS = {
    "iso": "I_VT_3D_XYZ",
    "top": "I_VT_VIEW_XY",
    "front": "I_VT_VIEW_XZ",
    "side": "I_VT_VIEW_YZ",
}


def zoom_all() -> dict:
    """Enquadra toda a estrutura na view ativa."""
    r = get_robot()
    try:
        r.project.ViewMngr.Refresh()
        r.project.ViewMngr.ZoomAll()
    except Exception:
        pass
    return {"status": "ok"}


def set_view(view: Literal["iso", "top", "front", "side"] = "iso") -> dict:
    """Troca o tipo de vista (isométrica, topo, frente, lateral)."""
    if view not in _VIEWS:
        raise ValueError(f"View inválida. Use: {list(_VIEWS)}")
    r = get_robot()
    try:
        enum_val = getattr(constants, _VIEWS[view])
        retry_on_busy(lambda: r.project.ViewMngr.SetView(enum_val))
    except Exception as e:
        raise RuntimeError(f"Falha ao mudar view: {e}") from e
    return {"status": "ok", "view": view}


def display_case(case: str) -> dict:
    """Mostra os carregamentos/resultados de um caso específico na tela."""
    r = get_robot()
    nr = case_number(case)
    try:
        r.project.ViewMngr.ResultsMngr.SelectedCase = nr
    except Exception:
        # caminho alternativo em versões mais antigas/novas
        try:
            r.project.SelectedCase = nr
        except Exception as e:
            raise RuntimeError(f"Falha ao selecionar caso na view: {e}") from e
    return {"status": "ok", "case": case, "number": nr}
