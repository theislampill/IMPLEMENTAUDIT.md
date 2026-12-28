# Context

Copy to `.IMPLEMENTAUDIT/runs/<run>/context.md` when a planned run needs it.

Stage 0 operating-context record. Live repo evidence wins over everything
recorded here.

| Field | Value |
|---|---|
| Repo root |  |
| Baseline ref (`git rev-parse HEAD` at run start) |  |
| Working-tree state at start | clean / dirty (summarize; never absorb pre-existing dirt into run evidence) |
| Invocation shape | embedded / direct / goal synthesis / governed casual-build intake |
| Route | greenfield / brownfield / mixed |
| Host / session constraints |  |
| Repo instructions read | AGENTS.md / CONTRIBUTING.md / CI files, with any conflicts noted |
| Earlier or other open runs | (`status` names them; read-only) |
| Message board | (`scripts/board.py list`: threads that concern this work) |

Owner decisions pending at intake:
