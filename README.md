# ChatRobot

Servidor MCP local para pilotar o **Autodesk Robot Structural Analysis Professional 2026** via COM, com linguagem natural pelo Claude Code.

Projeto irmão do [ChatAutoCad](../ChatAutoCad/) — mesma arquitetura (FastMCP + pywin32), domínio diferente: em vez de desenhar, aqui você modela, analisa e consulta resultados de estruturas.

## Como funciona

```
Usuário → Claude Code → MCP Server (chatrobot) → Robot COM → Projeto ativo
         (pt-br/en)     (FastMCP stdio)         (RobotOM 2026)
```

Claude recebe pedidos como "crie um pórtico 3D com pilares IPE 300 e rode a análise", decide quais tools chamar, executa no Robot aberto e reporta de volta.

## Unidades

Convenção de engenharia em toda a fronteira MCP:

- Comprimentos: **m**
- Forças: **kN** · Momentos: **kN·m**
- Pressões de painel: **kPa** · Tensões: **MPa**
- Ângulos em entrada: **graus** · Rotações em resultados: **rad**

Conversão para SI (o que o RobotOM usa) acontece dentro de `units.py`.

## Pré-requisitos

- Windows
- Python 3.11+
- Autodesk Robot Structural Analysis Professional **2026** instalado
- Robot aberto com um projeto ativo antes de chamar qualquer tool

## Instalação

```powershell
cd C:\Users\lucas\Code\ChatRobot
python -m venv .venv
.venv\Scripts\pip install -e .
```

O `.mcp.json` já registra o servidor apontando para `C:\Users\lucas\Code\ChatRobot\.venv\Scripts\python.exe`. No Claude Code, o MCP é detectado automaticamente.

## Smoke test

Com o Robot 2026 aberto:

```powershell
.venv\Scripts\python -c "from chatrobot.robot import get_robot; print(get_robot().app.Project.Name)"
```

Deve imprimir o nome do projeto atual.

## Tools (~45)

Agrupadas em:
- **Ciclo de vida**: `new_project`, `open_project`, `save`, `save_as`, `project_info`
- **Estrutura**: `structure_summary`, `clear_structure`
- **Materiais e seções**: `create_material_from_database`, `create_section_from_database`, `create_rectangular_section`, `create_panel_thickness_label`, listagens
- **Apoios**: `create_support_label`, `list_supports`
- **Nós**: `create_node`, `create_nodes_batch`, `list_nodes`, `get_node_info`, `delete_node`, `apply_support`
- **Barras**: `create_bar`, `create_bars_batch`, `list_bars`, `get_bar_info`, `delete_bar`, `assign_section`
- **Painéis / lajes**: `create_panel`, `list_panels`, `get_panel_info`, `delete_panel`, `assign_panel_thickness`
- **Cargas**: `create_load_case`, `add_nodal_load`, `add_bar_uniform_load`, `add_panel_pressure`, `list_load_cases`, `create_combination`
- **Análise**: `run_analysis`, `analysis_status`
- **Resultados**: `get_node_reaction`, `get_node_displacement`, `get_bar_forces`, `get_panel_stresses`, `max_results`
- **Visualização**: `zoom_all`, `set_view`, `display_case`, `screenshot`
- **Escape hatch**: `send_raw_com` (Python arbitrário contra o COM)

Detalhes por tool em [.claude/skills/chatrobot/SKILL.md](.claude/skills/chatrobot/SKILL.md).

## Exemplos via Claude Code

> "Crie um pórtico 3D 5×3 m, aço S355, pilares IPE 300, engaste na base, carga permanente 10 kN/m nas vigas, roda e me diz a reação máxima."

Claude chama em sequência: `new_project` → `create_material_from_database` → `create_section_from_database` → `create_nodes_batch` → `create_bars_batch` → `create_support_label` → `apply_support` → `create_load_case` → `add_bar_uniform_load` → `run_analysis` → `max_results` → `screenshot`.

## Troubleshooting

- **"Não foi possível conectar ao Robot"**: Robot não aberto, ou está em diálogo modal. Feche diálogos e tente de novo.
- **"Call was rejected by callee"**: o solver está rodando ou o Robot está ocupado. O wrapper já faz retry; se persistir, espere a operação no Robot.
- **"Label 'X' não encontrado"**: você tentou atribuir uma seção/material antes de criar o label. Crie primeiro com `create_section_from_database` ou `create_material_from_database`.
- **Enum do RobotOM diferente**: a v0.1 é calibrada para Robot 2026. Se algum enum não existir, o erro indica qual; use `send_raw_com` como workaround e abra um ajuste em `robot.py`/`registry.py`.

## Arquitetura

```
src/chatrobot/
├── server.py          FastMCP entrypoint + registro das ~45 tools
├── robot.py           wrapper COM thread-local, retry em RPC busy
├── registry.py        resolução de labels (sections/materials/supports/thicknesses) e casos
├── units.py           conversão m/kN/MPa/graus ↔ SI
└── tools/
    ├── file.py          novo/abrir/salvar projeto
    ├── structure.py     resumo, limpeza
    ├── materials.py     labels de material
    ├── sections.py      seções de barra + espessuras de painel
    ├── supports.py      labels de apoio
    ├── nodes.py         criação/edição/consulta de nós
    ├── bars.py          idem barras
    ├── panels.py        idem painéis/lajes
    ├── loads.py         casos, cargas nodais/barra/painel, combinações
    ├── analysis.py      run_analysis + status
    ├── results.py       reações, deslocamentos, esforços, tensões, extremos
    ├── view.py          zoom, mudança de vista, display de caso
    ├── capture.py       screenshot (PrintWindow)
    └── raw.py           send_raw_com (escape hatch)
```

Detalhes internos e quirks do RobotOM em [CLAUDE.md](CLAUDE.md).
