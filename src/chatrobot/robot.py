"""Wrapper sobre a API COM do Autodesk Robot Structural Analysis 2026.

FastMCP executa tools em worker threads (anyio threadpool). COM no Windows
é STA: cada thread precisa chamar CoInitialize e objetos COM não cruzam
threads. Solução: uma instância `Robot.Application` cacheada por thread.

Robot responde -2147418111 (RPC_E_CALL_REJECTED) quando está ocupado
(diálogo modal, análise em andamento, UI carregando) — mesmo padrão do
AutoCAD. Aplicamos retry com backoff leve.

Este wrapper fala SI com o COM (m, N, Pa, rad). A conversão de/para
unidades de engenharia (kN, MPa, graus) é responsabilidade dos módulos em
`tools/` via helpers de `units.py`.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterator, TypeVar

import pythoncom
from win32com.client import gencache

_tls = threading.local()

T = TypeVar("T")

RPC_E_CALL_REJECTED = -2147418111
RPC_E_SERVERCALL_RETRYLATER = -2147417846


class RobotUnavailable(RuntimeError):
    """Erro quando não dá pra falar com o Robot (fechado, sem projeto, diálogo modal)."""


@dataclass
class RobotApp:
    """Handles COM cacheadas para uso conveniente nos tools."""
    app: Any          # IRobotApplication
    project: Any      # IRobotProject
    structure: Any    # IRobotStructure
    labels: Any       # IRobotLabelServer (structure.Labels)
    nodes: Any        # IRobotNodeServer (structure.Nodes)
    bars: Any         # IRobotBarServer (structure.Bars)
    objects: Any      # IRobotObjObjectServer (structure.Objects — painéis)
    cases: Any        # IRobotCaseServer (structure.Cases)
    results: Any      # IRobotResultServer (structure.Results)


def _is_busy_error(e: Exception) -> bool:
    hresult = getattr(e, "hresult", None) or (e.args[0] if e.args else None)
    return hresult in (RPC_E_CALL_REJECTED, RPC_E_SERVERCALL_RETRYLATER)


def retry_on_busy(fn: Callable[[], T], attempts: int = 10, delay: float = 0.3) -> T:
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:
            if not _is_busy_error(e):
                raise
            last = e
            time.sleep(delay * (1 + i * 0.5))
    assert last is not None
    raise last


def _build_robot_app(app: Any) -> RobotApp:
    project = app.Project
    structure = project.Structure
    return RobotApp(
        app=app,
        project=project,
        structure=structure,
        labels=structure.Labels,
        nodes=structure.Nodes,
        bars=structure.Bars,
        objects=structure.Objects,
        cases=structure.Cases,
        results=structure.Results,
    )


def get_robot() -> RobotApp:
    """Retorna a `RobotApp` thread-local, criando na primeira chamada."""
    if getattr(_tls, "robot", None) is None:
        try:
            pythoncom.CoInitialize()
        except pythoncom.com_error:
            pass
        try:
            app = retry_on_busy(lambda: gencache.EnsureDispatch("Robot.Application"))
            # Força visibilidade e canal ativo
            try:
                app.Visible = 1
                app.Interactive = 1
            except Exception:
                pass
            retry_on_busy(lambda: app.Project.Name)  # toca pra validar o canal
            _tls.robot = _build_robot_app(app)
        except Exception as e:
            raise RobotUnavailable(
                "Não foi possível conectar ao Robot Structural Analysis. "
                "Verifique se o Robot 2026 está aberto com um projeto ativo "
                "e que não há diálogos modais abertos. "
                f"Detalhe: {e}"
            ) from e
    return _tls.robot


def refresh_robot() -> RobotApp:
    """Reconstrói o `RobotApp` (usar depois de new_project / open_project)."""
    r = get_robot()
    _tls.robot = _build_robot_app(r.app)
    return _tls.robot


def iter_collection(coll: Any) -> Iterator[Any]:
    """Itera uma IRobotCollection (1-indexed — RobotOM não funciona com for nativo)."""
    count = coll.Count
    for i in range(1, count + 1):
        yield coll.Get(i)


def get_node(number: int) -> Any:
    r = get_robot()
    try:
        return retry_on_busy(lambda: r.nodes.Get(number))
    except Exception as e:
        raise ValueError(f"Nó {number} não encontrado. Detalhe: {e}") from e


def get_bar(number: int) -> Any:
    r = get_robot()
    try:
        return retry_on_busy(lambda: r.bars.Get(number))
    except Exception as e:
        raise ValueError(f"Barra {number} não encontrada. Detalhe: {e}") from e


def get_panel(number: int) -> Any:
    r = get_robot()
    try:
        return retry_on_busy(lambda: r.objects.Get(number))
    except Exception as e:
        raise ValueError(f"Painel {number} não encontrado. Detalhe: {e}") from e


def next_free_node_number() -> int:
    r = get_robot()
    return int(r.nodes.FreeNumber)


def next_free_bar_number() -> int:
    r = get_robot()
    return int(r.bars.FreeNumber)


def next_free_object_number() -> int:
    r = get_robot()
    return int(r.objects.FreeNumber)
