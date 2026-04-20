"""Escape hatch: avalia Python arbitrário contra o COM do Robot."""
from __future__ import annotations

from ..robot import get_robot


def send_raw_com(expression: str) -> dict:
    """Avalia uma expressão Python com o COM do Robot em escopo.

    Disponíveis no namespace local: `robot` (RobotApp), `app`, `project`,
    `structure`, `labels`, `nodes`, `bars`, `objects`, `cases`, `results`.

    Use só quando nenhuma tool dedicada cobrir o caso — COM do Robot é
    vasto e esta escotilha dá acesso total.

    Args:
        expression: Uma expressão Python válida. Ex.:
            'structure.Nodes.Count',
            'project.Preferences.SetActiveDesignNorm(1)',
            'labels.Get(1, "IPE 300").Data.AX'.

    Retorna `repr(result)`.
    """
    robot = get_robot()
    scope = {
        "robot": robot,
        "app": robot.app,
        "project": robot.project,
        "structure": robot.structure,
        "labels": robot.labels,
        "nodes": robot.nodes,
        "bars": robot.bars,
        "objects": robot.objects,
        "cases": robot.cases,
        "results": robot.results,
    }
    result = eval(expression, {"__builtins__": {}}, scope)  # noqa: S307
    return {"status": "ok", "expression": expression, "result": repr(result)}
