"""Seções (BAR_SECTION) e espessuras de painel (PANEL_THICKNESS)."""
from __future__ import annotations

from win32com.client import constants

from ..registry import (
    LT_BAR_SECTION,
    LT_PANEL_THICKNESS,
    list_panel_thickness_names,
    list_section_names,
    resolve_material,
)
from ..robot import get_robot, retry_on_busy


def create_section_from_database(name: str, database: str | None = None) -> dict:
    """Cria um label de seção a partir do banco (perfis laminados, etc.).

    Args:
        name: Identificador local do label. Costuma coincidir com o nome
            do perfil: "IPE 300", "HEA 200", "W14x22".
        database: Nome do banco de seções a usar (ex.: "European", "American").
            Se omitido, usa o banco ativo.
    """
    r = get_robot()
    lbl = retry_on_busy(
        lambda: r.labels.Create(getattr(constants, LT_BAR_SECTION), name)
    )
    data = lbl.Data
    try:
        if database:
            data.LoadFromDBase2(name, database)
        else:
            data.LoadFromDBase(name)
    except Exception as e:
        raise ValueError(
            f"Seção '{name}' não encontrada no banco "
            f"{f'{database!r}' if database else 'ativo'}. Detalhe: {e}"
        ) from e
    r.labels.Store(lbl)
    return {"status": "ok", "name": name, "database": database}


def create_rectangular_section(
    name: str,
    width_m: float,
    height_m: float,
    material_name: str | None = None,
) -> dict:
    """Cria um label de seção retangular paramétrica (concreto, madeira, etc.).

    Args:
        name: Identificador local. Ex.: "VIGA 20x50".
        width_m: Largura (b) em metros.
        height_m: Altura (h) em metros.
        material_name: Label de material já criado (opcional).
    """
    if width_m <= 0 or height_m <= 0:
        raise ValueError("width_m e height_m devem ser positivos")
    r = get_robot()
    lbl = retry_on_busy(
        lambda: r.labels.Create(getattr(constants, LT_BAR_SECTION), name)
    )
    data = lbl.Data
    # IRobotBarSectionData: define tipo não-padrão (paramétrico concreto/retangular)
    try:
        data.Type = constants.I_BST_CONCR_BEAM_REC
        data.ShapeType = constants.I_BSST_CONCR_BEAM_REC
        rect = data.CreateNonstdData(constants.I_BSNDT_CONCR_BEAM_REC_B)
        # Propriedades do retângulo: B = largura, H = altura
        rect.B = width_m
        rect.H = height_m
        data.CalcNonstdGeometry()
    except Exception as e:
        raise ValueError(
            f"Falha criando seção retangular '{name}'. "
            f"Algum enum do Robot 2026 pode diferir — detalhe: {e}"
        ) from e
    if material_name:
        mat = resolve_material(material_name)
        data.MaterialName = mat.Name
    r.labels.Store(lbl)
    return {
        "status": "ok",
        "name": name,
        "width_m": width_m,
        "height_m": height_m,
        "material": material_name,
    }


def list_sections() -> dict:
    """Lista labels de seção (BAR_SECTION) definidos."""
    return {"sections": list_section_names()}


def create_panel_thickness_label(
    name: str, thickness_m: float, material_name: str
) -> dict:
    """Cria um label de espessura de painel/laje.

    Args:
        name: Identificador local. Ex.: "LAJE 15cm".
        thickness_m: Espessura em metros.
        material_name: Label de material já criado (obrigatório).
    """
    if thickness_m <= 0:
        raise ValueError("thickness_m deve ser positivo")
    r = get_robot()
    lbl = retry_on_busy(
        lambda: r.labels.Create(getattr(constants, LT_PANEL_THICKNESS), name)
    )
    data = lbl.Data
    try:
        data.ThicknessType = constants.I_TT_HOMOGENEOUS
        h_data = data.Data
        h_data.ThickConst = thickness_m
    except Exception as e:
        raise ValueError(
            f"Falha criando espessura de painel '{name}'. Detalhe: {e}"
        ) from e
    mat = resolve_material(material_name)
    data.MaterialName = mat.Name
    r.labels.Store(lbl)
    return {
        "status": "ok",
        "name": name,
        "thickness_m": thickness_m,
        "material": material_name,
    }


def list_panel_thicknesses() -> dict:
    """Lista labels de espessura de painel."""
    return {"thicknesses": list_panel_thickness_names()}
