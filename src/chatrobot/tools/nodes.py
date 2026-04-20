"""Nós da estrutura — pontos em 3D com eventuais apoios."""
from __future__ import annotations

from win32com.client import constants

from ..registry import LT_SUPPORT, resolve_support
from ..robot import (
    get_node,
    get_robot,
    iter_collection,
    next_free_node_number,
    retry_on_busy,
)


def _node_info(node) -> dict:
    return {
        "number": int(node.Number),
        "x": float(node.X),
        "y": float(node.Y),
        "z": float(node.Z),
    }


def create_node(
    x: float, y: float, z: float, number: int | None = None
) -> dict:
    """Cria um nó em (x, y, z) — coordenadas em metros.

    Args:
        x, y, z: Posição em metros.
        number: Número do nó (opcional). Se omitido usa o próximo livre.
    """
    r = get_robot()
    n = number if number is not None else next_free_node_number()
    retry_on_busy(lambda: r.nodes.Create(n, float(x), float(y), float(z)))
    return {"status": "ok", "number": n, "x": x, "y": y, "z": z}


def create_nodes_batch(points: list[list[float]]) -> dict:
    """Cria vários nós de uma vez (muito mais rápido que N chamadas).

    Args:
        points: Lista de [x, y, z] em metros.
    """
    if not points:
        return {"status": "ok", "created": []}
    r = get_robot()
    created: list[dict] = []
    for p in points:
        if len(p) != 3:
            raise ValueError(f"Cada ponto precisa ter 3 coordenadas, recebi: {p}")
        n = next_free_node_number()
        retry_on_busy(
            lambda n=n, p=p: r.nodes.Create(n, float(p[0]), float(p[1]), float(p[2]))
        )
        created.append({"number": n, "x": p[0], "y": p[1], "z": p[2]})
    return {"status": "ok", "created": created, "count": len(created)}


def list_nodes(limit: int = 100, offset: int = 0) -> dict:
    """Lista nós paginado.

    Args:
        limit: Máximo de nós nesta página.
        offset: Nós a pular do início.
    """
    r = get_robot()
    all_nodes = list(iter_collection(r.nodes))
    total = len(all_nodes)
    page = all_nodes[offset : offset + limit]
    return {
        "nodes": [_node_info(n) for n in page],
        "count": len(page),
        "offset": offset,
        "limit": limit,
        "total": total,
        "has_more": offset + len(page) < total,
    }


def get_node_info(number: int) -> dict:
    """Coordenadas e apoio do nó."""
    node = get_node(number)
    info = _node_info(node)
    try:
        if node.HasLabel(getattr(constants, LT_SUPPORT)):
            info["support"] = node.GetLabelName(getattr(constants, LT_SUPPORT))
    except Exception:
        pass
    return info


def delete_node(number: int) -> dict:
    """Apaga um nó. Falha se ele for extremo de alguma barra."""
    r = get_robot()
    retry_on_busy(lambda: r.nodes.Delete(str(number)))
    return {"status": "ok", "number": number}


def apply_support(node_numbers: list[int], support_name: str) -> dict:
    """Atribui um label de apoio já criado a um ou mais nós.

    Args:
        node_numbers: Lista de números de nós.
        support_name: Nome do label de apoio criado por `create_support_label`.
    """
    resolve_support(support_name)  # valida existência antes
    for n in node_numbers:
        node = get_node(n)
        node.SetLabel(getattr(constants, LT_SUPPORT), support_name)
    return {"status": "ok", "support": support_name, "nodes": list(node_numbers)}
