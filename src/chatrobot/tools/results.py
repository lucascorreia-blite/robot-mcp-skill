"""Consulta de resultados após `run_analysis`.

Saída em unidades de engenharia: kN, kN·m, m (deslocamentos em metros,
rotações em radianos), MPa.
"""
from __future__ import annotations

from typing import Literal

from ..registry import case_number
from ..robot import get_robot, iter_collection
from ..units import n_to_kn, nm_to_knm, pa_to_mpa


def _require_calculated() -> None:
    r = get_robot()
    if not bool(r.results.Calculated):
        raise RuntimeError(
            "O modelo não está calculado. Rode `run_analysis()` primeiro."
        )


def get_node_reaction(node: int, case: str) -> dict:
    """Reação de apoio num nó para um caso. Forças em kN, momentos em kN·m."""
    _require_calculated()
    r = get_robot()
    cnum = case_number(case)
    reactions = r.results.Nodes.Reactions
    val = reactions.Value(int(node), cnum)
    return {
        "node": node,
        "case": case,
        "fx_kN": n_to_kn(float(val.FX)),
        "fy_kN": n_to_kn(float(val.FY)),
        "fz_kN": n_to_kn(float(val.FZ)),
        "mx_kNm": nm_to_knm(float(val.MX)),
        "my_kNm": nm_to_knm(float(val.MY)),
        "mz_kNm": nm_to_knm(float(val.MZ)),
    }


def get_node_displacement(node: int, case: str) -> dict:
    """Deslocamento de um nó. Translações em m, rotações em rad."""
    _require_calculated()
    r = get_robot()
    cnum = case_number(case)
    disp = r.results.Nodes.Displacements
    val = disp.Value(int(node), cnum)
    return {
        "node": node,
        "case": case,
        "ux_m": float(val.UX),
        "uy_m": float(val.UY),
        "uz_m": float(val.UZ),
        "rx_rad": float(val.RX),
        "ry_rad": float(val.RY),
        "rz_rad": float(val.RZ),
    }


def get_bar_forces(bar: int, case: str, n_points: int = 5) -> dict:
    """Esforços ao longo da barra em `n_points` estações (relativas 0..1).

    Retorna N (axial), Vy/Vz (cortantes), Mt, My, Mz em kN e kN·m.
    """
    _require_calculated()
    r = get_robot()
    cnum = case_number(case)
    forces = r.results.Bars.Forces
    if n_points < 2:
        raise ValueError("n_points deve ser >= 2")
    points: list[dict] = []
    for i in range(n_points):
        rel = i / (n_points - 1)
        val = forces.Value(int(bar), cnum, rel)
        points.append({
            "relative_position": rel,
            "fx_kN": n_to_kn(float(val.FX)),
            "fy_kN": n_to_kn(float(val.FY)),
            "fz_kN": n_to_kn(float(val.FZ)),
            "mx_kNm": nm_to_knm(float(val.MX)),
            "my_kNm": nm_to_knm(float(val.MY)),
            "mz_kNm": nm_to_knm(float(val.MZ)),
        })
    return {"bar": bar, "case": case, "points": points}


def get_panel_stresses(panel: int, case: str) -> dict:
    """Tensões no centro do painel para um caso (MPa)."""
    _require_calculated()
    r = get_robot()
    cnum = case_number(case)
    stresses = r.results.FiniteElems.Stresses
    # API exata depende do Robot 2026; usa método de consulta no centro
    try:
        val = stresses.Value(int(panel), cnum)
        return {
            "panel": panel,
            "case": case,
            "sxx_MPa": pa_to_mpa(float(val.SXX)),
            "syy_MPa": pa_to_mpa(float(val.SYY)),
            "sxy_MPa": pa_to_mpa(float(val.SXY)),
        }
    except Exception as e:
        raise RuntimeError(
            f"Consulta de tensão em painel falhou (pode exigir malha finita "
            f"calculada). Detalhe: {e}"
        ) from e


def max_results(
    case: str,
    quantity: Literal[
        "reaction_fz", "displacement_uz", "bar_axial", "bar_moment_my"
    ],
) -> dict:
    """Extremos na estrutura para uma grandeza.

    Args:
        case: Caso de carga ou combinação.
        quantity:
            - reaction_fz: reação vertical (kN)
            - displacement_uz: deslocamento vertical (m)
            - bar_axial: força axial máxima em barra (kN, absoluto)
            - bar_moment_my: momento My máximo em barra (kN·m, absoluto)
    """
    _require_calculated()
    r = get_robot()
    cnum = case_number(case)

    if quantity in ("reaction_fz", "displacement_uz"):
        best: tuple[int, float] | None = None
        for node in iter_collection(r.nodes):
            n = int(node.Number)
            try:
                if quantity == "reaction_fz":
                    v = n_to_kn(float(r.results.Nodes.Reactions.Value(n, cnum).FZ))
                else:
                    v = float(r.results.Nodes.Displacements.Value(n, cnum).UZ)
            except Exception:
                continue
            if best is None or abs(v) > abs(best[1]):
                best = (n, v)
        if best is None:
            return {"case": case, "quantity": quantity, "value": None}
        label = "value_kN" if quantity == "reaction_fz" else "value_m"
        return {"case": case, "quantity": quantity, "node": best[0], label: best[1]}

    if quantity in ("bar_axial", "bar_moment_my"):
        best_b: tuple[int, float, float] | None = None
        for bar in iter_collection(r.bars):
            n = int(bar.Number)
            for rel in (0.0, 0.5, 1.0):
                try:
                    val = r.results.Bars.Forces.Value(n, cnum, rel)
                    v = (
                        n_to_kn(float(val.FX))
                        if quantity == "bar_axial"
                        else nm_to_knm(float(val.MY))
                    )
                except Exception:
                    continue
                if best_b is None or abs(v) > abs(best_b[1]):
                    best_b = (n, v, rel)
        if best_b is None:
            return {"case": case, "quantity": quantity, "value": None}
        unit = "kN" if quantity == "bar_axial" else "kNm"
        return {
            "case": case, "quantity": quantity,
            "bar": best_b[0], f"value_{unit}": best_b[1],
            "relative_position": best_b[2],
        }

    raise ValueError(f"Quantity desconhecida: {quantity}")
