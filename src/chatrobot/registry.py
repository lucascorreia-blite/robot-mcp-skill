"""Resolução e cache de labels e casos de carga.

O RobotOM usa "labels" para tudo que é reutilizável: seções, materiais,
apoios, espessuras de painel, liberações. Criar uma vez via
`labels.Create(label_type, name)`, preencher `.Data`, chamar
`labels.Store(lbl)`. Uma vez armazenado, o label é referenciado por nome.

Resultados exigem número do caso (não o nome) — cacheamos o mapeamento.
"""
from __future__ import annotations

from typing import Any

from win32com.client import constants

from .robot import get_robot, iter_collection, retry_on_busy

# Label types (IRobotLabelType) — verificar no Robot 2026 se algum nome mudar
_LABEL_TYPE_BAR_SECTION = "I_LT_BAR_SECTION"
_LABEL_TYPE_MATERIAL = "I_LT_MATERIAL"
_LABEL_TYPE_SUPPORT = "I_LT_SUPPORT"
_LABEL_TYPE_PANEL_THICKNESS = "I_LT_PANEL_THICKNESS"
_LABEL_TYPE_BAR_RELEASE = "I_LT_BAR_RELEASE"


def _label_type(name: str) -> int:
    """Resolve um nome de label type para seu valor enum em tempo de execução."""
    return getattr(constants, name)


def _resolve_label(label_type_name: str, name: str) -> Any:
    r = get_robot()
    try:
        return retry_on_busy(
            lambda: r.labels.Get(_label_type(label_type_name), name)
        )
    except Exception as e:
        available = _list_label_names(label_type_name)
        raise ValueError(
            f"Label '{name}' (tipo {label_type_name}) não encontrado. "
            f"Disponíveis: {', '.join(available) if available else '(nenhum)'}. "
            f"Detalhe: {e}"
        ) from e


def _list_label_names(label_type_name: str) -> list[str]:
    r = get_robot()
    try:
        coll = r.labels.GetMany(_label_type(label_type_name))
        return [coll.Get(i).Name for i in range(1, coll.Count + 1)]
    except Exception:
        return []


def resolve_section(name: str) -> Any:
    return _resolve_label(_LABEL_TYPE_BAR_SECTION, name)


def resolve_material(name: str) -> Any:
    return _resolve_label(_LABEL_TYPE_MATERIAL, name)


def resolve_support(name: str) -> Any:
    return _resolve_label(_LABEL_TYPE_SUPPORT, name)


def resolve_panel_thickness(name: str) -> Any:
    return _resolve_label(_LABEL_TYPE_PANEL_THICKNESS, name)


def resolve_case(name_or_number: str | int) -> Any:
    """Retorna o IRobotCase (ou subclasse). Aceita número direto ou nome."""
    r = get_robot()
    if isinstance(name_or_number, int):
        try:
            return retry_on_busy(lambda: r.cases.Get(name_or_number))
        except Exception as e:
            raise ValueError(f"Caso nº {name_or_number} não encontrado: {e}") from e
    # procura por nome
    for case in iter_collection(r.cases):
        if case.Name == name_or_number:
            return case
    available = [c.Name for c in iter_collection(r.cases)]
    raise ValueError(
        f"Caso '{name_or_number}' não encontrado. "
        f"Disponíveis: {', '.join(available) if available else '(nenhum)'}"
    )


def case_number(name_or_number: str | int) -> int:
    return int(resolve_case(name_or_number).Number)


def list_section_names() -> list[str]:
    return _list_label_names(_LABEL_TYPE_BAR_SECTION)


def list_material_names() -> list[str]:
    return _list_label_names(_LABEL_TYPE_MATERIAL)


def list_support_names() -> list[str]:
    return _list_label_names(_LABEL_TYPE_SUPPORT)


def list_panel_thickness_names() -> list[str]:
    return _list_label_names(_LABEL_TYPE_PANEL_THICKNESS)


# Constantes reexportadas para uso em tools
LT_BAR_SECTION = _LABEL_TYPE_BAR_SECTION
LT_MATERIAL = _LABEL_TYPE_MATERIAL
LT_SUPPORT = _LABEL_TYPE_SUPPORT
LT_PANEL_THICKNESS = _LABEL_TYPE_PANEL_THICKNESS
LT_BAR_RELEASE = _LABEL_TYPE_BAR_RELEASE
