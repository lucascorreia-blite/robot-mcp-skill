"""Materiais — labels do tipo MATERIAL."""
from __future__ import annotations

from win32com.client import constants

from ..registry import LT_MATERIAL, list_material_names
from ..robot import get_robot, retry_on_busy


def create_material_from_database(name: str, material_db_name: str) -> dict:
    """Cria um label de material a partir do banco de dados do Robot.

    Args:
        name: Nome do label (referência local). Ex.: "S355".
        material_db_name: Nome no banco do Robot. Ex.: "STEEL S355",
            "CONCRETE C30/37". Use o nome como aparece no Robot.
    """
    r = get_robot()
    lbl = retry_on_busy(
        lambda: r.labels.Create(getattr(constants, LT_MATERIAL), name)
    )
    try:
        lbl.Data.LoadFromDBase(material_db_name)
    except Exception as e:
        raise ValueError(
            f"Material '{material_db_name}' não encontrado no banco do Robot. "
            f"Detalhe: {e}"
        ) from e
    r.labels.Store(lbl)
    return {"status": "ok", "name": name, "db": material_db_name}


def list_materials() -> dict:
    """Lista os labels de material definidos no projeto."""
    return {"materials": list_material_names()}
