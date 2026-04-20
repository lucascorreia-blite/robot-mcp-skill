"""Painéis e lajes — elementos 2D em structure.Objects."""
from __future__ import annotations

from win32com.client import constants

from ..registry import (
    LT_MATERIAL,
    LT_PANEL_THICKNESS,
    resolve_material,
    resolve_panel_thickness,
)
from ..robot import (
    get_panel,
    get_robot,
    iter_collection,
    next_free_object_number,
    retry_on_busy,
)


def _panel_info(obj) -> dict:
    info: dict = {"number": int(obj.Number)}
    try:
        if obj.HasLabel(getattr(constants, LT_PANEL_THICKNESS)):
            info["thickness"] = obj.GetLabelName(
                getattr(constants, LT_PANEL_THICKNESS)
            )
    except Exception:
        pass
    try:
        if obj.HasLabel(getattr(constants, LT_MATERIAL)):
            info["material"] = obj.GetLabelName(getattr(constants, LT_MATERIAL))
    except Exception:
        pass
    return info


def create_panel(
    contour_node_numbers: list[int],
    thickness_name: str | None = None,
    material_name: str | None = None,
) -> dict:
    """Cria um painel (laje/placa) a partir de um contorno de nós existentes.

    O contorno deve ser fechado, dado na ordem do perímetro. Mínimo 3 nós.

    Args:
        contour_node_numbers: Lista de números de nós definindo o contorno.
        thickness_name: Label de espessura (opcional).
        material_name: Label de material (opcional).
    """
    if len(contour_node_numbers) < 3:
        raise ValueError("Contorno precisa de no mínimo 3 nós")
    r = get_robot()
    number = next_free_object_number()
    contour_str = " ".join(str(n) for n in contour_node_numbers)
    # Cria objeto tipo painel a partir da lista de nós — assinatura Robot 2026
    retry_on_busy(
        lambda: r.objects.CreateContour(number, contour_str)
    )
    panel = get_panel(number)
    try:
        panel.Main.Attribs.Meshed = 1
    except Exception:
        pass
    if thickness_name:
        resolve_panel_thickness(thickness_name)
        panel.SetLabel(getattr(constants, LT_PANEL_THICKNESS), thickness_name)
    if material_name:
        resolve_material(material_name)
        panel.SetLabel(getattr(constants, LT_MATERIAL), material_name)
    return {
        "status": "ok",
        "number": number,
        "contour": list(contour_node_numbers),
        "thickness": thickness_name,
        "material": material_name,
    }


def list_panels() -> dict:
    """Lista painéis definidos."""
    r = get_robot()
    return {
        "panels": [_panel_info(o) for o in iter_collection(r.objects)],
        "count": int(r.objects.Count),
    }


def get_panel_info(number: int) -> dict:
    """Dados do painel."""
    return _panel_info(get_panel(number))


def delete_panel(number: int) -> dict:
    """Apaga um painel."""
    r = get_robot()
    retry_on_busy(lambda: r.objects.Delete(str(number)))
    return {"status": "ok", "number": number}


def assign_panel_thickness(panel_numbers: list[int], thickness_name: str) -> dict:
    """Atribui uma espessura a um ou mais painéis."""
    resolve_panel_thickness(thickness_name)
    for n in panel_numbers:
        panel = get_panel(n)
        panel.SetLabel(getattr(constants, LT_PANEL_THICKNESS), thickness_name)
    return {"status": "ok", "thickness": thickness_name, "panels": list(panel_numbers)}
