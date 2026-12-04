"""Constructed R0035 source observations and the Codex hook wire; no native firing."""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

path = Path(__file__).with_name("native-work-graph-cases.py")
spec = importlib.util.spec_from_file_location("native_graph_cases", path)
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def load_adapter():
    path = Path(__file__).resolve().parents[1] / "scripts/work-graph-pretool.py"
    if not path.is_file():
        raise AssertionError("missing R0035 PreToolUse product adapter")
    spec = importlib.util.spec_from_file_location("work_graph_pretool", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class PreToolCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hook = load_adapter()
        cls.scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.scratch.cleanup)
        cls.profile = cls.hook.Profile("r0035_sib", "session-1", "/owner/repo")
        cls.request = {"task_name": cls.profile.task_name, "message": "Collect a bounded fixture observation."}
        cls.lane = cls.hook.LaneMapping("SIB", "lane-sib", cls.profile.task_name,
                                        cls.hook.request_digest(cls.request), "DAG_DISPATCH", "", "")
        cls.binding = {
            "host_id": "codex", "host_session_id": "session-1", "status": "ACTIVE",
            "binding_generation": "G0001", "controller_id": "owner", "claim_id": "claim",
            "explicit_run_root": "/owner/run", "repository_identity": "/owner/repo",
            "git_common_directory_identity": "/owner/repo/.git", "worktree_identity": "/owner/repo",
            "applicable_continuity_generation": "G0001", "applicable_continuity_receipt": "receipt",
        }
        cls.graph = cls.acquire()
        cls.pin = cls.capture(cls.graph)
        cls.current_graph = cls.acquire()
        cls.current_pin = cls.capture(cls.current_graph)
        cls.event = {
            "hook_event_name": "PreToolUse", "tool_name": "spawn_agent", "session_id": "session-1",
            "turn_id": "turn-1", "tool_use_id": "request-1", "cwd": "/owner/repo",
            "tool_input": cls.request.copy(),
        }

    @classmethod
    def acquire(cls, change=None):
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
        return fixture.graph(Path(cls.scratch.name), state, nodes)

    @classmethod
    def capture(cls, graph, **changes):
        selection = fixture.wg.select_native_frontier_v1(graph)
        lane = changes.pop("lane", cls.lane)
        lane = replace(lane, dispatch_id=selection["dispatch_id"],
                       input_digest=fixture.by_id(graph)["SIB"]["input_digest"])
        snapshot = cls.hook.Observation(graph, selection, cls.binding.copy(), "turn-1", lane)
        return cls.hook.capture_pin(cls.profile, "SIB", replace(snapshot, **changes))

    def compare(self, *, current=None, event=None, pin=None):
        data = json.dumps(self.event if event is None else event).encode()
        return self.hook.decide_event(
            self.profile, data, expected=self.pin if pin is None else pin,
            current=self.current_pin if current is None else current,
        )

    def test_current_independent_enqueue_continues_without_authority(self):
        before = copy.deepcopy(self.graph)
        self.assertIsNot(self.pin, self.current_pin)
        self.assertEqual(self.graph["binding"]["acquisition"], "CONSTRUCTED_FILESYSTEM")
        nodes = fixture.by_id(self.current_graph)
        self.assertEqual(nodes["SIB"]["state"], "READY")
        self.assertEqual(nodes["SCOPED"]["blocked_reasons"], ["ROUTE_UNSATISFIED"])
        self.assertEqual(self.compare(), self.hook.Decision("CONTINUE", "MATCHING_DAG_DISPATCH_REQUEST"))
        self.assertEqual(self.graph, before)
        self.assertEqual(self.compare().authority, "NONE")
        self.assertEqual(self.hook.wire_reply(self.compare()), (0, "", ""))

    def test_individual_stale_generations_and_foreign_turn(self):
        graph = self.acquire(lambda s, n: s["event"].update(id="new-event"))
        route = self.acquire(lambda s, n: s["context"]["route_facts"][0].update(generation="G0002"))
        for current, reason in (
            (self.capture(graph), "STALE_GRAPH"),
            (self.capture(route), "STALE_ROUTE"),
            (self.capture(self.graph, binding={**self.binding, "binding_generation": "G0002"}), "STALE_BINDING"),
            (self.capture(self.graph, binding={**self.binding, "claim_id": "foreign"}), "FOREIGN_BINDING"),
            (self.capture(self.graph, lane=replace(self.lane, lane_id="another-lane")), "FOREIGN_EXECUTOR_TASK"),
        ):
            with self.subTest(reason=reason):
                self.assertEqual(self.compare(current=current), self.hook.Decision("DENY", reason))
        for field in ("turn_id", "agent_id"):
            with self.subTest(field=field):
                self.assertEqual(
                    self.compare(event={**self.event, field: "foreign"}),
                    self.hook.Decision("DENY", "FOREIGN_EXECUTOR"),
                )

        event = {**self.event, "cwd": "/another/worktree"}
        self.assertEqual(self.compare(event=event), self.hook.Decision("DENY", "FOREIGN_WORKTREE"))

    def test_writer_and_resource_custody_are_distinct(self):
        for field, value, reason in (
            ("writes", ["semantic:unrelated-writer"], "WRITER_CUSTODY_CHANGED"),
            ("resources", ["semantic:unrelated-resource"], "RESOURCE_CUSTODY_CHANGED"),
        ):
            with self.subTest(field=field):
                graph = self.acquire(lambda s, n: n.update({field: value}))
                self.assertEqual(self.compare(current=self.capture(graph)), self.hook.Decision("DENY", reason))

    def test_graph_mapping_authority_dependency_and_route_holds(self):
        for label, change, reason in (
            ("effect", lambda s, n: n.update(effect="EXTERNAL"), "EFFECT_OUTSIDE_PROFILE"),
            ("authority", lambda s, n: n.update(authorization="MISSING"), "NODE_NOT_ELIGIBLE"),
            ("dependency", lambda s, n: n.update(requires=["OPTIONAL"]), "NODE_NOT_ELIGIBLE"),
            ("scoped-route", lambda s, n: n.update(route_scopes=["other"]), "NODE_NOT_ELIGIBLE"),
        ):
            with self.subTest(label=label):
                graph = self.acquire(change)
                self.assertEqual(self.compare(current=self.capture(graph)), self.hook.Decision("DENY", reason))
        wrong_effect = self.capture(self.graph, lane=replace(self.lane, effect_class="EXTERNAL_EFFECT"))
        self.assertEqual(self.compare(current=wrong_effect), self.hook.Decision("DENY", "EFFECT_OUTSIDE_PROFILE"))
        with self.assertRaisesRegex(ValueError, "node mapping"):
            observation = self.hook.Observation(
                self.graph, {**fixture.wg.select_native_frontier_v1(self.graph), "inputs": {}},
                self.binding, "turn-1", self.lane
            )
            self.hook.capture_pin(self.profile, "SIB", observation)

    def test_exact_request_and_unbound_tools_abstain(self):
        for request in (
            {**self.request, "message": "Collect a different bounded fixture observation."},
            {**self.request, "fork_turns": "none"},
        ):
            with self.subTest(request=request):
                event = {**self.event, "tool_input": request}
                self.assertEqual(self.compare(event=event), self.hook.Decision("DENY", "REQUEST_OUTSIDE_PROFILE"))
        for tool, command in (
            ("apply_patch", "inert edit descriptor"),
            ("Bash", "pwd"),
            ("Bash", "compiler --select-native /owner/run /owner/repo"),
            ("Bash", "route support descriptor"),
        ):
            event = {**self.event, "tool_name": tool, "tool_input": {"command": command}}
            self.assertEqual(self.compare(event=event), self.hook.Decision("OUTSIDE_SCOPE", "UNBOUND_TOOL"))
        other_task = {**self.event, "tool_input": {**self.request, "task_name": "another-task"}}
        self.assertEqual(self.compare(event=other_task), self.hook.Decision("OUTSIDE_SCOPE", "UNBOUND_TASK"))
        other_session = {**self.event, "session_id": "another-session"}
        self.assertEqual(self.compare(event=other_session), self.hook.Decision("OUTSIDE_SCOPE", "UNBOUND_TASK"))

    def test_extra_content_and_posttooluse_grant_nothing(self):
        event = {**self.event, "tool_input": {**self.request, "authority": "PERMITTED"}}
        self.assertEqual(self.compare(event=event), self.hook.Decision("DENY", "REQUEST_OUTSIDE_PROFILE"))
        event = {**self.event, "hook_event_name": "PostToolUse", "tool_response": {"status": "PASS"}}
        self.assertEqual(self.compare(event=event), self.hook.Decision("UNAVAILABLE", "NOT_A_PRETOOLUSE_EVENT"))

    def test_cli_uses_host_wire_without_a_caller_authority_channel(self):
        cmd = [sys.executable, "-I", "-S", "-B", self.hook.__file__,
               self.profile.task_name, self.profile.session_id, self.profile.worktree]
        for event, code, reason in (
            (self.event, 2, b"OWNER_OBSERVATION_UNAVAILABLE"),
            ({**self.event, "tool_name": "Bash", "tool_input": {"command": "pwd"}}, 0, b""),
            ({**self.event, "tool_input": {**self.request, "task_name": "another-task"}}, 0, b""),
            ({**self.event, "session_id": "another-session"}, 0, b""),
            ({**self.event, "owner": {"native_activation_proven": True}}, 2, b"OWNER_OBSERVATION_UNAVAILABLE"),
        ):
            with self.subTest(event=event):
                data = event if type(event) is bytes else json.dumps(event).encode()
                result = subprocess.run(cmd, input=data, capture_output=True, check=False)
                self.assertEqual(result.returncode, code)
                self.assertEqual(result.stdout, b"")
                self.assertIn(reason, result.stderr)
                if code == 0:
                    self.assertEqual(result.stderr, b"")


    def test_invalid_framing_does_not_claim_or_block_an_unknown_target(self):
        invalid = b'{"tool_name":"Bash","tool_name":"Read"}'
        outcome = self.hook.decide_event(self.profile, invalid)
        code, stdout, stderr = self.hook.wire_reply(outcome)
        self.assertEqual((outcome.outcome, code, stderr), ("UNAVAILABLE", 0, ""))
        self.assertIn("INVALID_HOOK_EVENT", json.loads(stdout)["systemMessage"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
