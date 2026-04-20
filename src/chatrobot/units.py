"""Conversão de unidades na fronteira do MCP.

RobotOM lê e escreve em SI (m, N, Pa, rad). O usuário e o LLM conversam em
unidades de engenharia (m, kN, kN·m, MPa, graus). Toda conversão acontece
nas tools (camada `tools/`) — o wrapper `robot.py` sempre fala SI com o COM.

Convenção: comprimento fica em metros nos dois lados (sem conversão).
"""
from __future__ import annotations

import math

KN = 1_000.0        # 1 kN = 1000 N
KNM = 1_000.0       # 1 kN·m = 1000 N·m
MPA = 1_000_000.0   # 1 MPa = 1e6 Pa
KPA = 1_000.0       # 1 kPa = 1000 Pa
DEG = math.pi / 180.0


def kn_to_n(v: float) -> float:
    return v * KN


def n_to_kn(v: float) -> float:
    return v / KN


def knm_to_nm(v: float) -> float:
    return v * KNM


def nm_to_knm(v: float) -> float:
    return v / KNM


def mpa_to_pa(v: float) -> float:
    return v * MPA


def pa_to_mpa(v: float) -> float:
    return v / MPA


def kpa_to_pa(v: float) -> float:
    return v * KPA


def pa_to_kpa(v: float) -> float:
    return v / KPA


def deg_to_rad(v: float) -> float:
    return v * DEG


def rad_to_deg(v: float) -> float:
    return v / DEG
