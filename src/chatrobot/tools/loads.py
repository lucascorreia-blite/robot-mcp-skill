"""Casos de carga, carregamentos e combinações.

Entrada/saída em unidades de engenharia:
- Forças: kN (convertidas para N no COM)
- Momentos: kN·m (convertidos para N·m)
- Pressão de painel: kPa (convertida para Pa)
"""
from __future__ import annotations

from typing import Literal

from win32com.client import constants

from ..registry import case_number, resolve_case
from ..robot import get_robot, iter_collection, retry_on_busy
from ..units import kn_to_n, knm_to_nm, kpa_to_pa

_NATURES = {
    "dead": "I_CN_PERMANENT",
    "live": "I_CN_EXPLOATATION",
    "wind": "I_CN_WIND",
    "snow": "I_CN_SNOW",
    "seismic": "I_CN_SEISMIC",
    "accidental": "I_CN_ACCIDENTAL",
    "temperature": "I_CN_TEMPERATURE",
    "other": "I_CN_EXPLOATATION",
}

_COMBO_TYPES = {
    "uls": "I_CBT_ULS",
    "sls": "I_CBT_SLS",
    "accidental": "I_CBT_ACC",
}


def create_load_case(
    name: str,
    nature: Literal[
        "dead", "live", "wind", "snow", "seismic", "accidental",
        "temperature", "other"
    ] = "dead",
) -> dict:
    """Cria um caso de carga simples (análise linear estática).

    Args:
        name: Nome do caso. Ex.: "DL", "LL", "WX".
        nature: Natureza da carga (afeta combinações automáticas).
    """
    if nature not in _NATURES:
        raise ValueError(f"Natureza inválida '{nature}'. Use: {list(_NATURES)}")
    r = get_robot()
    nature_enum = getattr(constants, _NATURES[nature])
    case = retry_on_busy(
        lambda: r.cases.CreateSimple(
            r.cases.FreeNumber,
            name,
            nature_enum,
            constants.I_CAT_STATIC_LINEAR,
        )
    )
    return {"status": "ok", "name": name, "number": int(case.Number), "nature": nature}


def list_load_cases() -> dict:
    """Lista todos os casos e combinações."""
    r = get_robot()
    cases: list[dict] = []
    for c in iter_collection(r.cases):
        cases.append({
            "number": int(c.Number),
            "name": c.Name,
            "type": str(c.Type),
        })
    return {"cases": cases, "count": len(cases)}


def add_nodal_load(
    case: str,
    node_numbers: list[int],
    fx: float = 0.0, fy: float = 0.0, fz: float = 0.0,
    mx: float = 0.0, my: float = 0.0, mz: float = 0.0,
) -> dict:
    """Aplica força/momento nodal. Forças em kN, momentos em kN·m.

    Args:
        case: Nome ou número do caso de carga.
        node_numbers: Lista de nós alvo.
        fx, fy, fz: Componentes de força em kN (globais).
        mx, my, mz: Componentes de momento em kN·m (globais).
    """
    c = resolve_case(case)
    rec = c.Records
    new_rec = rec.Create(constants.I_LRT_NODE_FORCE)
    new_rec.SetValue(constants.I_NFRV_FX, kn_to_n(fx))
    new_rec.SetValue(constants.I_NFRV_FY, kn_to_n(fy))
    new_rec.SetValue(constants.I_NFRV_FZ, kn_to_n(fz))
    new_rec.SetValue(constants.I_NFRV_CX, knm_to_nm(mx))
    new_rec.SetValue(constants.I_NFRV_CY, knm_to_nm(my))
    new_rec.SetValue(constants.I_NFRV_CZ, knm_to_nm(mz))
    new_rec.Objects.FromText(" ".join(str(n) for n in node_numbers))
    return {
        "status": "ok",
        "case": case,
        "nodes": list(node_numbers),
        "fx_kN": fx, "fy_kN": fy, "fz_kN": fz,
        "mx_kNm": mx, "my_kNm": my, "mz_kNm": mz,
    }


def add_bar_uniform_load(
    case: str,
    bar_numbers: list[int],
    px: float = 0.0, py: float = 0.0, pz: float = 0.0,
    local: bool = False,
) -> dict:
    """Carga uniformemente distribuída em barras. Valores em kN/m.

    Args:
        case: Nome ou número do caso.
        bar_numbers: Barras alvo.
        px, py, pz: Componentes em kN/m.
        local: Se True, usa eixos locais da barra; senão globais.
    """
    c = resolve_case(case)
    new_rec = c.Records.Create(constants.I_LRT_BAR_UNIFORM)
    new_rec.SetValue(constants.I_BURV_PX, kn_to_n(px))
    new_rec.SetValue(constants.I_BURV_PY, kn_to_n(py))
    new_rec.SetValue(constants.I_BURV_PZ, kn_to_n(pz))
    new_rec.SetValue(constants.I_BURV_LOCAL_SYSTEM, 1 if local else 0)
    new_rec.Objects.FromText(" ".join(str(n) for n in bar_numbers))
    return {
        "status": "ok",
        "case": case,
        "bars": list(bar_numbers),
        "px_kNm": px, "py_kNm": py, "pz_kNm": pz,
        "local": local,
    }


def add_panel_pressure(
    case: str,
    panel_numbers: list[int],
    pressure_kPa: float,
) -> dict:
    """Carga de pressão uniforme em painéis. Valor em kPa (= kN/m²).

    Positiva na direção normal (Z local do painel).
    """
    c = resolve_case(case)
    new_rec = c.Records.Create(constants.I_LRT_UNIFORM)
    new_rec.SetValue(constants.I_URV_PZ, kpa_to_pa(pressure_kPa))
    new_rec.Objects.FromText(" ".join(str(n) for n in panel_numbers))
    return {
        "status": "ok",
        "case": case,
        "panels": list(panel_numbers),
        "pressure_kPa": pressure_kPa,
    }


def create_combination(
    name: str,
    components: dict[str, float],
    combo_type: Literal["uls", "sls", "accidental"] = "uls",
) -> dict:
    """Cria uma combinação linear de casos com fatores.

    Args:
        name: Nome da combinação. Ex.: "ELU 1".
        components: Mapa {nome_do_caso: fator}. Ex.: {"DL": 1.35, "LL": 1.5}.
        combo_type: 'uls' (ELU), 'sls' (ELS) ou 'accidental'.
    """
    if combo_type not in _COMBO_TYPES:
        raise ValueError(f"combo_type inválido. Use: {list(_COMBO_TYPES)}")
    r = get_robot()
    combo_enum = getattr(constants, _COMBO_TYPES[combo_type])
    combo = retry_on_busy(
        lambda: r.cases.CreateCombination(
            r.cases.FreeNumber,
            name,
            combo_enum,
            constants.I_CNT_SLS if combo_type == "sls" else constants.I_CNT_ULS,
            constants.I_CAT_COMB,
        )
    )
    case_factors = combo.CaseFactors
    for case_name, factor in components.items():
        nr = case_number(case_name)
        case_factors.New(nr, float(factor))
    return {
        "status": "ok",
        "name": name,
        "number": int(combo.Number),
        "components": dict(components),
        "type": combo_type,
    }
