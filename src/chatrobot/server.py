"""Entrypoint do servidor MCP ChatRobot.

Roda via stdio (padrão FastMCP) e é registrado no Claude Code via .mcp.json.
Exige Robot Structural Analysis Professional 2026 aberto com um projeto
ativo antes de qualquer chamada.
"""
from __future__ import annotations

from fastmcp import FastMCP

from .tools import (
    analysis,
    bars,
    capture,
    file,
    loads,
    materials,
    nodes,
    panels,
    raw,
    results,
    sections,
    structure,
    supports,
    view,
)

mcp: FastMCP = FastMCP(
    name="chatrobot",
    instructions=(
        "Servidor MCP para pilotar uma instância local do Autodesk Robot "
        "Structural Analysis Professional 2026 via COM.\n"
        "UNIDADES: toda entrada/saída numérica em m, kN, kN·m, MPa, graus. "
        "Comprimentos em metros. Rotações retornadas em radianos.\n"
        "Categorias de tools:\n"
        "- new_project/open_project/save/save_as/project_info : ciclo de vida.\n"
        "- structure_summary/clear_structure : inspeção e limpeza global.\n"
        "- create_material_from_database/list_materials : materiais (labels).\n"
        "- create_section_from_database/create_rectangular_section/list_sections/"
        "create_panel_thickness_label/list_panel_thicknesses : seções e espessuras.\n"
        "- create_support_label/list_supports : apoios nodais.\n"
        "- create_node/create_nodes_batch/list_nodes/get_node_info/delete_node/"
        "apply_support : nós.\n"
        "- create_bar/create_bars_batch/list_bars/get_bar_info/delete_bar/"
        "assign_section : barras (vigas, pilares).\n"
        "- create_panel/list_panels/get_panel_info/delete_panel/"
        "assign_panel_thickness : painéis e lajes.\n"
        "- create_load_case/add_nodal_load/add_bar_uniform_load/"
        "add_panel_pressure/list_load_cases/create_combination : cargas e combos.\n"
        "- run_analysis/analysis_status : roda o solver e consulta status.\n"
        "- get_node_reaction/get_node_displacement/get_bar_forces/"
        "get_panel_stresses/max_results : resultados (exige modelo calculado).\n"
        "- zoom_all/set_view/display_case/screenshot : visualização.\n"
        "- send_raw_com : escape hatch para qualquer chamada COM não coberta.\n"
        "O Robot precisa estar ABERTO com um projeto ativo antes de qualquer chamada."
    ),
)

# Ciclo de vida do projeto
mcp.tool(file.new_project)
mcp.tool(file.open_project)
mcp.tool(file.save)
mcp.tool(file.save_as)
mcp.tool(file.project_info)

# Estrutura (resumo/limpeza)
mcp.tool(structure.structure_summary)
mcp.tool(structure.clear_structure)

# Materiais
mcp.tool(materials.create_material_from_database)
mcp.tool(materials.list_materials)

# Seções e espessuras de painel
mcp.tool(sections.create_section_from_database)
mcp.tool(sections.create_rectangular_section)
mcp.tool(sections.list_sections)
mcp.tool(sections.create_panel_thickness_label)
mcp.tool(sections.list_panel_thicknesses)

# Apoios
mcp.tool(supports.create_support_label)
mcp.tool(supports.list_supports)

# Nós
mcp.tool(nodes.create_node)
mcp.tool(nodes.create_nodes_batch)
mcp.tool(nodes.list_nodes)
mcp.tool(nodes.get_node_info)
mcp.tool(nodes.delete_node)
mcp.tool(nodes.apply_support)

# Barras
mcp.tool(bars.create_bar)
mcp.tool(bars.create_bars_batch)
mcp.tool(bars.list_bars)
mcp.tool(bars.get_bar_info)
mcp.tool(bars.delete_bar)
mcp.tool(bars.assign_section)

# Painéis / lajes
mcp.tool(panels.create_panel)
mcp.tool(panels.list_panels)
mcp.tool(panels.get_panel_info)
mcp.tool(panels.delete_panel)
mcp.tool(panels.assign_panel_thickness)

# Cargas
mcp.tool(loads.create_load_case)
mcp.tool(loads.add_nodal_load)
mcp.tool(loads.add_bar_uniform_load)
mcp.tool(loads.add_panel_pressure)
mcp.tool(loads.list_load_cases)
mcp.tool(loads.create_combination)

# Análise
mcp.tool(analysis.run_analysis)
mcp.tool(analysis.analysis_status)

# Resultados
mcp.tool(results.get_node_reaction)
mcp.tool(results.get_node_displacement)
mcp.tool(results.get_bar_forces)
mcp.tool(results.get_panel_stresses)
mcp.tool(results.max_results)

# Visualização
mcp.tool(view.zoom_all)
mcp.tool(view.set_view)
mcp.tool(view.display_case)
mcp.tool(capture.screenshot)

# Escape hatch
mcp.tool(raw.send_raw_com)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
