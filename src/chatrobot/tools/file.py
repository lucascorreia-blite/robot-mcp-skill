"""Tools de ciclo de vida do projeto: novo, abrir, salvar, info."""
from __future__ import annotations

from typing import Literal

from win32com.client import constants

from ..robot import get_robot, refresh_robot, retry_on_busy

_STRUCTURE_TYPES = {
    "frame_2d": "I_PT_FRAME_2D",
    "frame_3d": "I_PT_FRAME_3D",
    "truss_2d": "I_PT_TRUSS_2D",
    "truss_3d": "I_PT_TRUSS_3D",
    "grillage": "I_PT_GRILLAGE",
    "shell": "I_PT_SHELL",
    "plate": "I_PT_PLATE",
}


def new_project(structure_type: Literal[
    "frame_2d", "frame_3d", "truss_2d", "truss_3d", "grillage", "shell", "plate"
] = "frame_3d") -> dict:
    """Cria um novo projeto Robot e escolhe o tipo de estrutura.

    Args:
        structure_type: Tipo da estrutura. Default 'frame_3d' (pórtico 3D).
    """
    if structure_type not in _STRUCTURE_TYPES:
        raise ValueError(
            f"Tipo inválido '{structure_type}'. "
            f"Use um de: {', '.join(_STRUCTURE_TYPES)}"
        )
    r = get_robot()
    enum_name = _STRUCTURE_TYPES[structure_type]
    retry_on_busy(lambda: r.project.New(getattr(constants, enum_name)))
    refresh_robot()
    return {"status": "ok", "structure_type": structure_type}


def open_project(path: str) -> dict:
    """Abre um arquivo .rtd existente.

    Args:
        path: Caminho absoluto para o arquivo .rtd.
    """
    r = get_robot()
    retry_on_busy(lambda: r.project.Open(path))
    refresh_robot()
    return {"status": "ok", "path": path}


def save() -> dict:
    """Salva o projeto atual."""
    r = get_robot()
    retry_on_busy(lambda: r.project.Save())
    return {"status": "ok", "path": r.project.FileName}


def save_as(path: str) -> dict:
    """Salva o projeto num novo caminho .rtd.

    Args:
        path: Caminho absoluto de destino.
    """
    r = get_robot()
    retry_on_busy(lambda: r.project.SaveAs(path))
    return {"status": "ok", "path": path}


def project_info() -> dict:
    """Retorna nome, caminho, tipo de estrutura e contadores."""
    r = get_robot()
    return {
        "name": r.project.Name,
        "path": r.project.FileName,
        "nodes_count": int(r.nodes.Count),
        "bars_count": int(r.bars.Count),
        "objects_count": int(r.objects.Count),
        "cases_count": int(r.cases.Count),
    }
