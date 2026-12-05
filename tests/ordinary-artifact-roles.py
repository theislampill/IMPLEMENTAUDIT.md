#!/usr/bin/env python3
"""Actual member/pair controls; constructed owner transport, no operational grant."""
from __future__ import annotations

import argparse
import ast
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--standalone", type=Path, required=True)
    args = parser.parse_args()
    package = load("role_package_owner", ROOT / "scripts/package-contract.py")
    populations = {"canonical_plugin": args.plugin.resolve(strict=True),
                   "standalone_compatibility": args.standalone.resolve(strict=True)}
    full_shell = (ROOT / "skills/implementaudit/scripts/claim-run.sh").read_bytes()
    full_claim = load("role_full_claim", ROOT / "skills/implementaudit/scripts/claim-run-rotation.py")
    full_route = load("role_source_git_route", ROOT / "skills/implementaudit/scripts/route-ordinary.py")
    checks = []

    def check(name, value):
        assert value, name
        checks.append(name)

    def refusal(name, owner, operation, message):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            try:
                operation()
            except SystemExit as error:
                assert error.code == 2, (name, error.code)
            else:
                raise AssertionError(name + ": accepted")
        value = json.loads(stream.getvalue())
        check(name, value["advance_allowed"] is False and message in value["error"])

    def default_python_body(raw, name):
        node = copy.deepcopy(next(item for item in ast.parse(raw).body
                                  if isinstance(item, ast.FunctionDef) and item.name == name))
        branches = [item for item in node.body if isinstance(item, ast.If)
                    and any(isinstance(value, ast.Constant) and value.value == "IMPLEMENTAUDIT_PYTHON_PROFILE"
                            for value in ast.walk(item.test))]
        assert len(branches) == 1, name
        node.body.remove(branches[0])
        return ast.dump(node)

    selected_modules = {}
    for role, population in populations.items():
        governor = population / "skills/implementaudit" if role == "canonical_plugin" else population
        scripts = governor / "scripts"
        route_path = scripts / "route-ordinary.py"
        route = load("role_" + role + "_route", route_path)
        claim = load("role_" + role + "_claim", scripts / "claim-run-rotation.py")
        selected_modules[role] = (scripts, route, claim)
        expected_pair = package.ordinary_claim_pair(ROOT, role)
        pair = {name: (len((scripts / name).read_bytes()), hashlib.sha256((scripts / name).read_bytes()).hexdigest())
                for name in expected_pair}
        check(role + ":physical-current-pair", route._R0039_RETAINED_PREDECESSOR_OWNERS_V1 == (pair,)
              and route._R0039_RETAINED_PREDECESSOR_OWNER_V1 == pair)
        for name, raw in expected_pair.items():
            check(role + ":exact-derived-" + name, (scripts / name).read_bytes() == raw)
        shell = (scripts / "claim-run.sh").read_bytes()
        expected = ("expected_bytes = " + str(pair["claim-run-rotation.py"][0]) + '\nexpected_sha256 = "'
                    + pair["claim-run-rotation.py"][1] + '"\n').encode()
        check(role + ":shell-pins-physical-companion", shell.count(expected) == 1)
        check(role + ":honest-route-projection", route_path.read_bytes()
              == package.ordinary_route_projection(ROOT, artifact_role=role))
        check(role + ":registry-values-unchanged", json.loads((population / package.PACKAGE_NAME).read_bytes())
              == package.load_json(ROOT / package.CONTRACT_PATH))
        check(role + ":source-git-pair-is-distinct", expected_pair["claim-run-rotation.py"]
              != (ROOT / "skills/implementaudit/scripts/claim-run-rotation.py").read_bytes())
        check(role + ":generic-carrier-present", all(callable(getattr(route, name)) for name in
              ("command_decide_transaction", "command_open", "command_return", "command_complete",
               "command_observe_current", "command_admit_current", "command_consume")))
        if role == "canonical_plugin":
            check(role + ":pro-constructor-absent", not (scripts / "host-runtime-view.py").exists())
            check(role + ":no-pro-inspection-profile", route._R0034_PRIVATE_PROFILE_CLAIM_V1 is None)
            for name in ("trusted_host_executable", "pure_route_environment"):
                check(role + ":default-route-body-" + name,
                      default_python_body(route_path.read_bytes(), name)
                      == default_python_body(Path(full_route.__file__).read_bytes(), name))
            check(role + ":default-claim-environment-body",
                  default_python_body((scripts / "claim-run-rotation.py").read_bytes(), "git_environment")
                  == default_python_body(Path(full_claim.__file__).read_bytes(), "git_environment"))
            start, end = b"  # Inspect executable identity", b"reject_coordination_reparse()"
            check(role + ":default-shell-selector-bytes",
                  shell[shell.index(start):shell.index(end)] == full_shell[full_shell.index(start):full_shell.index(end)])
        else:
            check(role + ":complete-pro-constructor",
                  (scripts / "host-runtime-view.py").read_bytes()
                  == (ROOT / "skills/implementaudit/scripts/host-runtime-view.py").read_bytes())
            check(role + ":exact-pro-inspection-shell-pin", route._R0034_PRIVATE_PROFILE_CLAIM_V1 == pair["claim-run.sh"])
            old_pin = re.search(rb'expected_bytes = [0-9]+\nexpected_sha256 = "[0-9a-f]{64}"\n', full_shell).group()
            check(role + ":pro-shell-only-companion-pin-changed", shell == full_shell.replace(old_pin, expected, 1))

    canonical_scripts, canonical_route, canonical_claim = selected_modules["canonical_plugin"]
    with patch.dict(os.environ, {}, clear=True):
        check("unset-profile:claim-environment-equal", canonical_claim.git_environment() == full_claim.git_environment())
        check("unset-profile:pure-route-environment-equal", canonical_route.pure_route_environment() == full_route.pure_route_environment())
    with tempfile.TemporaryDirectory(prefix="ordinary-role-controls-") as temporary:
        temporary = Path(temporary)
        no_tools = temporary / "no-tools"; no_tools.mkdir()
        allocation = temporary / "must-not-allocate"
        # Actual shell dispatch, fixed shell binary, no inherited startup or
        # usable external tools. The unsupported profile must exit before
        # allocation even in the paths that do not select an interpreter.
        for label, value in (("empty", ""), ("known", "chatgpt-pro-private-root-v1"), ("foreign", "unselected")):
            environment = {"PATH": str(no_tools), "LC_ALL": "C", "IMPLEMENTAUDIT_BASE": str(allocation),
                           "IMPLEMENTAUDIT_PYTHON_PROFILE": value}
            for number, arguments in enumerate(([], ["--micro", "fixture"], ["--controller", "fixture"],
                                                ["--inspect-runtime-profile"], ["--inspect-runtime-profile", "extra"])):
                observed = subprocess.run([shutil.which("bash"), str(canonical_scripts / "claim-run.sh"), *arguments],
                                          env=environment, cwd=temporary, capture_output=True, timeout=5)
                check("selected-" + label + ":shell-dispatch-" + str(number), observed.returncode == 1
                      and observed.stdout == observed.stderr == b"" and not allocation.exists())
            with patch.dict(os.environ, {"IMPLEMENTAUDIT_PYTHON_PROFILE": value}, clear=True):
                with patch.object(canonical_route.subprocess, "run", side_effect=AssertionError("unsupported profile launched a tool")):
                    refusal("selected-" + label + ":route-tool", canonical_route,
                            lambda: canonical_route.trusted_host_executable(temporary, "bash"), "unavailable in canonical")
                    refusal("selected-" + label + ":route-read-environment", canonical_route,
                            canonical_route.pure_route_environment, "unavailable in canonical")
                try:
                    canonical_claim.git_environment()
                except canonical_claim.RotationError as error:
                    check("selected-" + label + ":claim-environment", "unavailable in canonical" in str(error))
                else:
                    raise AssertionError("unavailable claim profile was propagated")

        # Invoke only the unchanged read-only selector definitions. This is
        # not a run/continuity operation or a fabricated eligible-host positive.
        if os.name == "posix":
            selector_results = []
            for body in (full_shell, (canonical_scripts / "claim-run.sh").read_bytes()):
                prefix = body[:body.index(b"reject_coordination_reparse()")]
                selector_results.append(subprocess.run([shutil.which("bash"), "-c",
                    (prefix + b"select_claim_python\n").decode()], cwd=temporary,
                    env={"PATH": os.defpath, "LC_ALL": "C", "IMPLEMENTAUDIT_PYTHON": sys.executable},
                    capture_output=True, timeout=5))
            check("unset-profile:actual-read-only-selector-equal",
                  [(r.returncode, r.stdout, r.stderr) for r in selector_results][0]
                  == [(r.returncode, r.stdout, r.stderr) for r in selector_results][1])
            if os.stat("/").st_uid != 0:
                check("unset-profile:actual-mapped-root-remains-ineligible",
                      selector_results[1].returncode == 1 and selector_results[1].stdout == b"")

        # An exact old ORIGINAL14 link is received through the actual selected
        # physical pair. Only its owner transport/ref observations are fixtures;
        # this never creates a controller, Git object/ref, H0 store or grant.
        repo = temporary / "target"; repo.mkdir()
        run_root = repo / "runs" / "fixture-run"; run_root.mkdir(parents=True)
        controller, claim_id, generation = "history-control", "a" * 32, "G0003"
        pointer_ref = "refs/implementaudit/current-generations/" + controller
        prefix = "refs/implementaudit/continuity-receipts/" + controller + "/"
        token, current_receipt = prefix + generation + "@" + "3" * 40, prefix + "G0004@" + "4" * 40
        fields = ["implementaudit.continuity-receipt.v3", controller, claim_id, "runs/fixture-run", generation,
                  "5" * 40, pointer_ref, "6" * 40, *(["0" * 64] * 4), "retained-next-action", prefix + "G0001@" + "1" * 40]
        observation = {"schema": "implementaudit.retained-continuity-predecessor-observation.v1", "receipt_domain": "ORIGINAL14",
            "controller": controller, "claim_id": claim_id, "run_root_identity": "runs/fixture-run",
            "current_receipt_token": current_receipt, "current_pointer_token": pointer_ref + "@" + "7" * 40,
            "receipt_token": token, "continuity_epoch": generation, "pointer_token": pointer_ref + "@" + fields[7],
            "predecessor_receipt_token": fields[13], "authority_ceiling": "HISTORICAL_LINK_ONLY",
            "grants": {"currentness": False, "effect": False, "native": False}}
        reply = (json.dumps(observation, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
        for role, (scripts, selected, _) in selected_modules.items():
            copied = temporary / role
            shutil.copytree(scripts, copied)
            route = load("role_history_" + role, copied / "route-ordinary.py")
            calls = []

            def transport(command, **kwargs):
                calls.append(command)
                assert command[1] == "-c" and command[2].encode() == (copied / "claim-run.sh").read_bytes()
                return subprocess.CompletedProcess(command, 0, reply, b"")

            def receive():
                return route.original14_retained_predecessor_v1(repo, token, fields,
                    controller=controller, claim=claim_id, run_identity=run_root.name, generation=generation,
                    current_receipt=current_receipt, explicit_run_root=str(run_root))

            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(route, "trusted_host_executable", return_value=Path("/fixture/bash")))
                stack.enter_context(patch.object(route, "canonical_ref_oid", side_effect=lambda repo, ref, label: "7" * 40 if ref == pointer_ref else "3" * 40))
                stack.enter_context(patch.object(route.subprocess, "run", side_effect=transport))
                check(role + ":actual-pair-historical-receiving", receive() == fields[13] and len(calls) == 1)
                original = (copied / "claim-run-rotation.py").read_bytes()
                foreign = selected_modules["standalone_compatibility" if role == "canonical_plugin" else "canonical_plugin"][0]
                (copied / "claim-run-rotation.py").write_bytes((foreign / "claim-run-rotation.py").read_bytes())
                calls.clear()
                refusal(role + ":mixed-pair-before-owner-transport", route, receive, "original14 history owner")
                check(role + ":mixed-pair-no-owner-call", calls == [])
                (copied / "claim-run-rotation.py").write_bytes(original)
                fields[13] = prefix + "G0003@" + "1" * 40
                refusal(role + ":non-earlier-original14-link-refuses", route, receive, "strictly earlier")
                fields[13] = prefix + "G0001@" + "1" * 40
                def changed_transport(command, **kwargs):
                    result = transport(command, **kwargs)
                    path = copied / "claim-run-rotation.py"
                    replacement = copied / "replacement.py"; replacement.write_bytes(path.read_bytes()); replacement.chmod(path.stat().st_mode & 0o777)
                    os.replace(replacement, path)
                    return result
                with patch.object(route.subprocess, "run", side_effect=changed_transport):
                    refusal(role + ":same-byte-pair-replacement-closing-refuses", route, receive, "changed during observation")

    check("both-roles:compiler-source-identical", (selected_modules["canonical_plugin"][0] / "compile-work-graph.py").read_bytes()
          == (selected_modules["standalone_compatibility"][0] / "compile-work-graph.py").read_bytes())
    print(json.dumps({"scope": "ACTUAL_MEMBER_ROLE_AND_CONSTRUCTED_HISTORY_COMPONENT_ONLY",
                      "controls": len(checks), "passed": checks, "package_budget_admission": False,
                      "installed_selection": False, "native_admission": False, "operational_admission": False}, sort_keys=True))


if __name__ == "__main__":
    main()
