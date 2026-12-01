"""Write the constructed R0035 native run used by the Claude PreToolUse live kit.

Usage: python -I -B tests/live/claude-pretool/make-run.py <EMPTY_RUN_ROOT>

The run is the same constructed fixture the deterministic controls use: node
SIB is a READY, PERMITTED, READ_ONLY TASK placed as a delegated executor
candidate, and a sibling SCOPED node is held by an unsatisfied route fact.
It is constructed source, not a live campaign.
"""
import importlib.util
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[3]


def load_fixture():
    spec = importlib.util.spec_from_file_location("native_graph_cases", REPO / "tests/native-work-graph-cases.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(root, change=None):
    """Write the constructed run under root; `change(state, sib)` may vary it."""
    fixture = load_fixture()
    state, nodes = fixture.fixture()
    target = next(node for node in nodes if node["id"] == "SIB")
    target["context"]["locality"] = "CHILD"
    nodes.append(fixture.node("SCOPED", "ROOT", route_scopes=["other"]))
    state["nodes"].append("SCOPED")
    state["context"]["route_facts"] = [{
        "schema": "implementaudit.work-graph-route-fact.v1", "scope": "other",
        "obligation": "obligation", "generation": "G0001", "binding": "G0001",
        "continuity": "G0001", "status": "BLOCKED", "satisfaction": None,
        "expected_satisfaction": None, "source_digest": "a" * 64,
    }]
    if change:
        change(state, target)
    return fixture.graph(Path(root), state, nodes)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: make-run.py <EMPTY_RUN_ROOT>")
    root = Path(sys.argv[1]).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise SystemExit("run root must be empty")
    graph = build(root)
    sys.stdout.write(f"constructed run {root} graph {graph['digest']}\n")
