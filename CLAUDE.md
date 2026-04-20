# CLAUDE.md — notas internas do ChatRobot

Notas de desenvolvimento para futuras sessões do Claude Code que forem mexer aqui. Projeto irmão do ChatAutoCad — mesma arquitetura, domínio diferente (FEA estrutural).

## O que isso é

Servidor FastMCP (stdio) que expõe ~45 tools para modelar, analisar e consultar resultados no Robot Structural Analysis 2026. O Claude Code invoca essas tools conforme o pedido do usuário.

Fluxo:

```
Claude Code → python -m chatrobot.server → FastMCP → tools/*.py → robot.py (COM thread-local) → RobotOM (Robot.Application)
```

## Stack

- Python 3.11+
- `fastmcp>=2.0`
- `pywin32>=306` — `EnsureDispatch`, `CoInitialize`, `win32gui`/`win32ui` pra screenshot
- `pydantic>=2.0` — validação via type hints das tools
- `pillow>=10.0` — BGRA → PNG

Entry point: `chatrobot = "chatrobot.server:main"` em [pyproject.toml](pyproject.toml).

## Unidades — regra de ouro

**Na camada de tools**: m, kN, kN·m, MPa (tensões), kPa (pressão de painel), graus.
**No wrapper `robot.py` e chamadas COM diretas**: SI (m, N, Pa, rad).

Conversão vive em [src/chatrobot/units.py](src/chatrobot/units.py). Toda tool que recebe força/momento/pressão **tem que converter antes de passar pro COM**; toda que retorna número vindo do COM **tem que converter antes de devolver pro usuário**. Nunca vaze número cru.

Comprimentos são metros nos dois lados — sem conversão.

## Threading e COM

FastMCP roda tools num thread pool (anyio). COM no Windows é STA — cada thread precisa do próprio `CoInitialize` e do próprio dispatch de `Robot.Application`. Resolvido com `threading.local()` em [robot.py](src/chatrobot/robot.py).

Robot responde `RPC_E_CALL_REJECTED` (-2147418111) quando está ocupado (diálogo modal, análise rodando). `retry_on_busy` faz 10 tentativas com backoff suave. Mesmo HRESULT do AutoCAD — o wrapper é 1:1 com o do ChatAutoCad.

## A mecânica de labels (**o detalhe mais importante**)

RobotOM organiza tudo reutilizável em "labels":
- **Seções de barra** (`I_LT_BAR_SECTION`) — IPE, HEA, retangular paramétrica
- **Materiais** (`I_LT_MATERIAL`) — S355, C30, etc.
- **Apoios** (`I_LT_SUPPORT`) — engaste, rótula, rolete
- **Espessura de painel** (`I_LT_PANEL_THICKNESS`) — laje 15 cm etc.
- **Liberações de barra** (`I_LT_BAR_RELEASE`)

Fluxo canônico para criar um label:

```python
lbl = labels.Create(label_type_enum, "nome")
lbl.Data.Campo1 = valor1
lbl.Data.Campo2 = valor2
labels.Store(lbl)   # *** esquecer isso não persiste o label ***
```

Depois, atribuir por **nome** em quantos elementos quiser:

```python
bar.SetLabel(I_LT_BAR_SECTION, "IPE 300")
```

Resolução e listagem vivem em [src/chatrobot/registry.py](src/chatrobot/registry.py) — mensagens de erro já listam os labels disponíveis.

## Collections 1-indexed

`IRobotCollection` (Nodes, Bars, Cases, Labels.GetMany(...), etc.) **não funciona com `for x in coll`**. Use `coll.Get(i)` com `i ∈ [1, coll.Count]`. O helper `iter_collection(coll)` em [robot.py](src/chatrobot/robot.py) faz isso corretamente.

## Casos de carga: nome vs número

Ao criar um caso com `cases.CreateSimple(nr, name, nature, analysis_type)`, o Robot guarda tanto o número (`case.Number`) quanto o nome. **A API de resultados (`Results.Nodes.Reactions.Value(node_nr, case_nr)`) exige o número**, não o nome. `registry.case_number(name_or_number)` faz o lookup.

## Painéis vivem em `structure.Objects`

Não existe `structure.Panels`. Painéis/lajes/placas são `IRobotObjObject` em [tools/panels.py](src/chatrobot/tools/panels.py), criados com `objects.CreateContour(number, "n1 n2 n3 ...")`. O contorno pode ser referenciado por números de nós.

## Análise pode retornar antes de `IsCalculated` virar True

`CalcEngine.Calculate()` é nominalmente síncrono mas em cenários pontuais o flag `Results.Calculated` demora a refletir. [tools/analysis.py](src/chatrobot/tools/analysis.py) faz polling com timeout (default 120 s).

## Screenshot: HWND do Robot

Tentativa em ordem:
1. `app.MainWindowHandle` (se existir nesta versão)
2. `app.HWND`
3. `app.WindowHandle`
4. Fallback: `win32gui.EnumWindows` filtrando título contendo "Robot Structural Analysis" ou "Autodesk Robot".

Captura via `PrintWindow` com flag `PW_RENDERFULLCONTENT = 0x00000002` — funciona mesmo se a janela está parcialmente ocluída. Código quase 1:1 com `chatautocad/tools/capture.py`.

## Riscos conhecidos do RobotOM (v0.1, Robot 2026)

Decidimos não fazer spike prévio — os pontos abaixo podem precisar de ajuste no primeiro teste:

1. **Enum `I_PT_*`** em `new_project` — nomes costumam ser estáveis mas verifique se algum foi renomeado no 2026.
2. **Assinatura de `CreateSimple`** no case server — usamos `(number, name, nature, analysis_type)`. Se der erro de arity, experimentar variações (nome/natureza primeiro, sem número).
3. **`CreateCombination`** — há múltiplas assinaturas dependendo da versão. Se falhar, cair pro método de criação em duas etapas (criar caso e depois adicionar fatores).
4. **`labels.Data.Type = I_BST_CONCR_BEAM_REC`** em seção retangular — o nome do enum pode variar; se falhar, checar `I_BST_*` existentes via `send_raw_com("dir(constants)")`.
5. **`stresses.Value(panel, case)`** — API de tensões em painel depende de malha finita calculada; em v0.1 expomos mas avisamos no erro.

**Diagnóstico rápido**: se algo falhar com `AttributeError` em `constants.X`, o enum nome está errado. Use `send_raw_com("[n for n in dir(__import__('win32com.client').client.constants) if 'BST' in n]")` (adaptando o filtro) pra listar enums existentes.

## Extending / próximos passos

Fora do escopo da v0.1 — vai em v0.2+:
- Dimensionamento (aço EN 1993, concreto NBR 6118) — vive em módulos separados do RobotOM
- Análise modal, buckling, não-linear
- Cargas trapezoidais, térmicas, de apoio
- Liberações de barra mais ricas
- Resultados em painéis com integração de malha FE
- Grupos de barras/nós com operações em lote
- Importação/exportação DXF/IFC

## Referências

- Projeto irmão: `..\ChatAutoCad\` — `cad.py` serve de molde pro `robot.py`, `tools/capture.py` é reaproveitável, `CLAUDE.md` e `SKILL.md` são os moldes da documentação.
- Robot API reference: documentação Autodesk (RobotOM). As constantes `I_*` vivem em `win32com.client.constants` depois que `EnsureDispatch("Robot.Application")` registra a typelib.

## Estrutura atual (v0.1)

```
C:\Users\lucas\Code\ChatRobot\
├── .mcp.json                                caminho absoluto do python do venv
├── .gitignore
├── pyproject.toml
├── CLAUDE.md                                este arquivo
├── README.md
├── .claude/skills/chatrobot/SKILL.md        gatilhos + menu de tools
└── src/chatrobot/
    ├── __init__.py
    ├── server.py                            FastMCP entrypoint; 46 @mcp.tool()
    ├── robot.py                             wrapper COM thread-local
    ├── units.py                             conversão m/kN/MPa/graus ↔ SI
    ├── registry.py                          resolução de labels + casos
    └── tools/                               14 módulos (file/structure/materials/sections/supports/nodes/bars/panels/loads/analysis/results/view/capture/raw)
```

## Smoke test manual

Com Robot 2026 aberto e um projeto:

```powershell
.venv\Scripts\python -c "from chatrobot.robot import get_robot; print(get_robot().app.Project.Name)"
```

Fluxo completo pra validar a v0.1 via Claude Code (ver plan file `~/.claude/plans/analise-uma-pasta-que-toasty-moore.md` seção "Verificação end-to-end").
