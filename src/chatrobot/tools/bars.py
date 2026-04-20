"""Barras — elementos 1D (vigas, pilares, tirantes)."""
from __future__ import annotations

from win32com.client import constants

from ..registry import LT_BAR_SECTION, LT_MATERIAL, resolve_material, resolve_section
from ..robot import (
    get_bar,
    get_node,
    get_robot,
    iter_collection,
    next_free_bar_number,
    retry_on_busy,
)


def _bar_info(bar) -> dict:
    info = {
        "number": int(bar.Number),
        "start_node": int(bar.StartNode),
        "end_node": int(bar.EndNode),
        "length_m": float(bar.Length),
    }
    try:
        if bar.HasLabel(getattr(constants, LT_BAR_SECTION)):
            info["section"] = bar.GetLabelName(getattr(constants, LT_BAR_SECTION))
    except Exception:
        pass
    try:
        if bar.HasLabel(getattr(constants, LT_MATERIAL)):
            info["material"] = bar.GetLabelName(getattr(constants, LT_MATERIAL))
    except Exception:
        pass
    return info


def _apply_bar_labels(bar, section: str | None, material: str | None) -> None:
    if section:
        resolve_section(section)
        bar.SetLabel(getattr(constants, LT_BAR_SECTION), section)
    if material:
        resolve_material(material)
        bar.SetLabel(getattr(constants, LT_MATERIAL), material)


def create_bar(
    node_start: int,
    node_end: int,
    section: str | None = None,
    material: str | None = None,
    number: int | None = None,
) -> dict:
    """Cria uma barra ligando dois nós.

    Args:
        node_start: Número do nó inicial (já deve existir).
        node_end: Número do nó final.
        section: Nome do label de seção (opcional).
        material: Nome do label de material (opcional).
        number: Número da barra (opcional; usa próximo livre se omitido).
    """
    get_node(node_start)  # valida
    get_node(node_end)
    r = get_robot()
    n = number if number is not None else next_free_bar_number()
    retry_on_busy(lambda: r.bars.Create(n, int(node_start), int(node_end)))
    bar = get_bar(n)
    _apply_bar_labels(bar, section, material)
    return {
        "status": "ok",
        "number": n,
        "start_node": node_start,
        "end_node": node_end,
        "section": section,
        "material": material,
    }


def create_bars_batch(bars: list[dict]) -> dict:
    """Cria várias barras. Cada item: {node_start, node_end, section?, material?}.

    Args:
        bars: Lista de dicts com chaves `node_start`, `node_end`, opcionais
            `section` e `material`.
    """
    r = get_robot()
    created: list[dict] = []
    for item in bars:
        ns = int(item["node_start"])
        ne = int(item["node_end"])
        get_node(ns)
        get_node(ne)
        n = next_free_bar_number()
        retry_on_busy(lambda n=n, ns=ns, ne=ne: r.bars.Create(n, ns, ne))
        bar = get_bar(n)
        _apply_bar_labels(bar, item.get("section"), item.get("material"))
        created.append({
            "number": n, "start_node": ns, "end_node": ne,
            "section": item.get("section"), "material": item.get("material"),
        })
    return {"status": "ok", "created": created, "count": len(created)}


def list_bars(limit: int = 100, offset: int = 0) -> dict:
    """Lista barras paginado."""
    r = get_robot()
    all_bars = list(iter_collection(r.bars))
    total = len(all_bars)
    page = all_bars[offset : offset + limit]
    return {
        "bars": [_bar_info(b) for b in page],
        "count": len(page),
        "offset": offset,
        "limit": limit,
        "total": total,
        "has_more": offset + len(page) < total,
    }


def get_bar_info(number: int) -> dict:
    """Dados completos de uma barra."""
    return _bar_info(get_bar(number))


def delete_bar(number: int) -> dict:
    """Apaga uma barra."""
    r = get_robot()
    retry_on_busy(lambda: r.bars.Delete(str(number)))
    return {"status": "ok", "number": number}


def assign_section(bar_numbers: list[int], section_name: str) -> dict:
    """Atribui (ou troca) a seção de uma ou mais barras."""
    resolve_section(section_name)
    for n in bar_numbers:
        bar = get_bar(n)
        bar.SetLabel(getattr(constants, LT_BAR_SECTION), section_name)
    return {"status": "ok", "section": section_name, "bars": list(bar_numbers)}
