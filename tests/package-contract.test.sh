#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

fail() {
  printf 'package-contract.test: %s\n' "$*" >&2
  exit 1
}

checker="scripts/check-package-contract.sh"
[ -x "$checker" ] || fail "canonical package-contract checker is absent"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

make_fixture() {
  local target="$1"
  mkdir -p "$target/package" "$target/.codex-plugin" \
    "$target/.claude-plugin" "$target/skills/implementaudit/references" \
    "$target/skills/implementaudit/scripts" "$target/skills/implementaudit/templates" \
    "$target/skills/audit-state" "$target/skills/audit-assess" \
    "$target/skills/audit-implement" "$target/skills/audit-andon"
  cp package/implementaudit-package.json "$target/package/"
  cp .codex-plugin/plugin.json "$target/.codex-plugin/"
  cp .claude-plugin/plugin.json "$target/.claude-plugin/"
  cp .claude-plugin/marketplace.json "$target/.claude-plugin/"
  local skill
  for skill in implementaudit audit-state audit-assess audit-implement audit-andon; do
    printf '%s\n' \
      '---' \
      "name: $skill" \
      'description: Package-contract fixture.' \
      'metadata:' \
      '  version: "0.4.1"' \
      '---' \
      >"$target/skills/$skill/SKILL.md"
  done
}

expect_reject() {
  local label="$1" fixture="$2" expected="$3" output
  if output="$(bash "$checker" --repo-root "$fixture" 2>&1)"; then
    fail "accepted negative fixture: $label"
  fi
  case "$output" in
    *"$expected"*) ;;
    *) fail "wrong rejection for $label: $output" ;;
  esac
}

valid="$tmp/valid"
make_fixture "$valid"
bash "$checker" --repo-root "$valid"

missing_skill="$tmp/missing-skill"
make_fixture "$missing_skill"
rm "$missing_skill/skills/audit-assess/SKILL.md"
expect_reject missing-skill "$missing_skill" "model-facing skill population"

extra_skill="$tmp/extra-skill"
make_fixture "$extra_skill"
mkdir -p "$extra_skill/skills/invented-child"
cp "$extra_skill/skills/audit-state/SKILL.md" \
  "$extra_skill/skills/invented-child/SKILL.md"
expect_reject extra-skill "$extra_skill" "model-facing skill population"

renamed_skill="$tmp/renamed-skill"
make_fixture "$renamed_skill"
mv "$renamed_skill/skills/audit-state" "$renamed_skill/skills/audit-context"
expect_reject renamed-skill "$renamed_skill" "model-facing skill population"

duplicate_required="$tmp/duplicate-required"
make_fixture "$duplicate_required"
python - "$duplicate_required/package/implementaudit-package.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["required_skills"].append("audit-implement")
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject duplicate-required "$duplicate_required" "required_skills"

duplicate_internal="$tmp/duplicate-internal"
make_fixture "$duplicate_internal"
python - "$duplicate_internal/package/implementaudit-package.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["internal_skills"].append(dict(data["internal_skills"][-1]))
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject duplicate-internal "$duplicate_internal" "internal_skills"

partial_internal="$tmp/partial-internal"
make_fixture "$partial_internal"
python - "$partial_internal/package/implementaudit-package.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["internal_skills"] = data["internal_skills"][:-1]
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject partial-internal "$partial_internal" "internal_skills"

wrong_maintainer_flag="$tmp/wrong-maintainer-flag"
make_fixture "$wrong_maintainer_flag"
python - "$wrong_maintainer_flag/package/implementaudit-package.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["internal_skills"][0]["maintainer_only"] = True
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject wrong-maintainer-flag "$wrong_maintainer_flag" "internal_skills"

wrong_direct_entry="$tmp/wrong-direct-entry"
make_fixture "$wrong_direct_entry"
python - "$wrong_direct_entry/package/implementaudit-package.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["internal_skills"][-1]["directly_invocable"] = False
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject wrong-direct-entry "$wrong_direct_entry" "internal_skills"

independent_version="$tmp/independent-version"
make_fixture "$independent_version"
python - "$independent_version/skills/audit-assess/SKILL.md" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
path.write_text(text.replace('version: "0.4.1"', 'version: "9.9.9"'), encoding="utf-8")
PY
expect_reject independent-version "$independent_version" "audit-assess runtime version"

wrong_version="$tmp/wrong-version"
make_fixture "$wrong_version"
python - "$wrong_version/.codex-plugin/plugin.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["version"] = "9.9.9"
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject manifest-version-drift "$wrong_version" ".codex-plugin/plugin.json content"

missing_manifest="$tmp/missing-manifest"
make_fixture "$missing_manifest"
rm "$missing_manifest/.codex-plugin/plugin.json"
expect_reject missing-codex-manifest "$missing_manifest" "missing required JSON file"

missing_author="$tmp/missing-author"
make_fixture "$missing_author"
python - "$missing_author/.codex-plugin/plugin.json" \
  "$missing_author/.claude-plugin/plugin.json" <<'PY'
import json
import pathlib
import sys

for raw_path in sys.argv[1:]:
    path = pathlib.Path(raw_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("author", None)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject missing-publisher-author "$missing_author" ".codex-plugin/plugin.json content"

wrong_owner="$tmp/wrong-marketplace-owner"
make_fixture "$wrong_owner"
python - "$wrong_owner/.claude-plugin/marketplace.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["owner"] = {"name": "unbound-owner"}
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject wrong-marketplace-owner "$wrong_owner" ".claude-plugin/marketplace.json content"

changed_cap="$tmp/changed-cap"
make_fixture "$changed_cap"
python - "$changed_cap/package/implementaudit-package.json" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["budgets"]["canonical_plugin"]["cap_bytes"] = 400000
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_reject post-review-cap-edit "$changed_cap" "budgets"

for mutation in missing-reserve reduced-reserve unapproved-revision \
    missing-revision substituted-approval substituted-approval-path changed-history \
    changed-first-approval-history changed-second-history changed-third-history \
    changed-sixth-history changed-sixth-reserve-history missing-sixth-history \
    changed-seventh-history changed-eighth-history missing-eighth-history changed-eighth-reserve-history \
    changed-ninth-history missing-ninth-history changed-ninth-reserve-history \
    changed-tenth-history missing-tenth-history changed-tenth-reserve-history \
    unexpected-current-as-history historical-v10 historical-v9 historical-v8 historical-v7 historical-v5 historical-v6 missing-history; do
  fixture="$tmp/$mutation"
  make_fixture "$fixture"
  python - "$fixture/package/implementaudit-package.json" "$mutation" <<'PY'
import copy
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
mutation = sys.argv[2]
data = json.loads(path.read_text(encoding="utf-8"))
if mutation == "missing-reserve":
    data["budgets"]["standalone_compatibility"].pop("reserve_bytes", None)
elif mutation == "reduced-reserve":
    data["budgets"]["canonical_plugin"]["reserve_bytes"] = 1999
elif mutation == "unapproved-revision":
    data.setdefault("budget_revision", {})["revision"] = 12
elif mutation == "missing-revision":
    data.pop("budget_revision", None)
elif mutation == "substituted-approval":
    data.setdefault("budget_revision", {}).setdefault("owner_approval", {})["sha256"] = "0" * 64
elif mutation == "substituted-approval-path":
    data["budget_revision"]["owner_approval"]["path"] = "package/budgets/pr255-v6-owner-approval.md"
elif mutation == "changed-history":
    history = copy.deepcopy(data.get("budget_history", {"1": data["budgets"]}))
    history["1"]["canonical_plugin"]["cap_bytes"] = 393216
    data["budget_history"] = history
elif mutation == "changed-first-approval-history":
    data["budget_history"]["1"]["canonical_plugin"]["reviewed_work_order_sha256"] = "0" * 64
elif mutation == "changed-second-history":
    data["budget_history"]["2"]["canonical_plugin"]["cap_bytes"] = 458752
elif mutation == "changed-third-history":
    data["budget_history"]["3"]["canonical_plugin"]["cap_bytes"] = 589824
elif mutation == "changed-sixth-history":
    data["budget_history"]["6"]["canonical_plugin"]["cap_bytes"] = 720896
elif mutation == "changed-sixth-reserve-history":
    data["budget_history"]["6"]["standalone_compatibility"]["reserve_bytes"] = 1999
elif mutation == "missing-sixth-history":
    data["budget_history"].pop("6")
elif mutation == "unexpected-current-as-history":
    data["budget_history"]["11"] = data["budgets"]
elif mutation == "changed-seventh-history":
    data["budget_history"]["7"]["canonical_plugin"]["cap_bytes"] = 786432
elif mutation == "changed-eighth-history":
    data["budget_history"]["8"]["canonical_plugin"]["cap_bytes"] = 851968
elif mutation == "missing-eighth-history":
    data["budget_history"].pop("8")
elif mutation == "changed-eighth-reserve-history":
    data["budget_history"]["8"]["standalone_compatibility"]["reserve_bytes"] = 1999
elif mutation == "changed-ninth-history":
    data["budget_history"]["9"]["standalone_compatibility"]["cap_bytes"] = 851968
elif mutation == "missing-ninth-history":
    data["budget_history"].pop("9")
elif mutation == "changed-ninth-reserve-history":
    data["budget_history"]["9"]["standalone_compatibility"]["reserve_bytes"] = 1999
elif mutation == "changed-tenth-history":
    data["budget_history"]["10"]["canonical_plugin"]["cap_bytes"] = 917504
elif mutation == "missing-tenth-history":
    data["budget_history"].pop("10")
elif mutation == "changed-tenth-reserve-history":
    data["budget_history"]["10"]["standalone_compatibility"]["reserve_bytes"] = 1999
elif mutation == "historical-v10":
    data["budget_revision"] = {
        "revision": 10,
        "applicability": "prospective",
        "owner": "DG18",
        "supersedes_revision": 9,
        "owner_approval": {
            "path": "package/budgets/dg18-v10-owner-approval.md",
            "sha256": "9891f13214e09a2ba3153aa27bb8a8bd5bb7b561a7457271b0c28399c1ddc5a6"
        }
    }
    data["budgets"] = copy.deepcopy(data["budget_history"]["10"])
elif mutation == "historical-v9":
    data["budget_revision"] = {
        "revision": 9,
        "applicability": "prospective",
        "owner": "DG18",
        "supersedes_revision": 8,
        "owner_approval": {
            "path": "package/budgets/dg18-v9-owner-approval.md",
            "sha256": "a07cc0ac853e011d4c99f49ef6101e1f4ec035e3d0b2fb718e9e573e7cb0dfe2"
        }
    }
    data["budgets"] = copy.deepcopy(data["budget_history"]["9"])
elif mutation == "historical-v8":
    data["budget_revision"] = {
        "revision": 8,
        "applicability": "prospective",
        "owner": "DG18",
        "supersedes_revision": 7,
        "owner_approval": {
            "path": "package/budgets/dg18-v8-owner-approval.md",
            "sha256": "d3be0c8865dd4616dc8d8e7b8c2576f528233504d1c0ec614780093f79ab5b8c"
        }
    }
    data["budgets"] = copy.deepcopy(data["budget_history"]["8"])
elif mutation == "historical-v7":
    data["budget_revision"] = {
        "revision": 7, "applicability": "prospective", "owner": "DG18",
        "supersedes_revision": 6,
        "owner_approval": {
            "path": "package/budgets/dg18-v7-owner-approval.md",
            "sha256": "d055e1ab3d0c97fcbe1e4ada5dbdd61f56e00c71980819475953ca86d5923e30",
        },
    }
    data["budgets"] = copy.deepcopy(data["budget_history"]["7"])
elif mutation == "historical-v5":
    data["budget_revision"] = {
        "revision": 5, "applicability": "prospective", "owner": "PR255_COMPOSITE",
        "supersedes_revision": 4,
        "owner_approval": {
            "path": "package/budgets/pr255-v5-owner-approval.md",
            "sha256": "9cce88d8d9822c42fcaa485ffbb8a82cf9b53256c93ca926969448d3affc1538",
        },
    }
    data["budgets"]["canonical_plugin"]["reserve_bytes"] = 1240
elif mutation == "historical-v6":
    data["budget_revision"] = {
        "revision": 6, "applicability": "prospective", "owner": "PR255_COMPOSITE",
        "supersedes_revision": 5,
        "owner_approval": {
            "path": "package/budgets/pr255-v6-owner-approval.md",
            "sha256": "473e69644d4ff99d125c9569971c87cc8c90d0510a6991eed35ef00bf7e80b86",
        },
    }
    data["budgets"] = copy.deepcopy(data["budget_history"]["6"])
elif mutation == "missing-history":
    data.pop("budget_history", None)
else:
    raise SystemExit(f"unknown mutation: {mutation}")
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
  case "$mutation" in
    *reserve) expected="budgets" ;;
    *history) expected="budget_history" ;;
    *) expected="budget_revision" ;;
  esac
  expect_reject "$mutation" "$fixture" "$expected"
done

expect_budget_reject() {
  local role="$1" size="$2" expected="$3" output
  if output="$(bash "$checker" --check-budget-size "$role" "$size" 2>&1)"; then
    fail "$role accepted $size bytes"
  fi
  case "$output" in
    *"$expected"*) ;;
    *) fail "wrong budget rejection for $role at $size bytes: $output" ;;
  esac
}

# Retain the original CLI refusal order when both inputs are invalid.
expect_budget_reject unknown_role not-an-integer "unknown artifact budget role"
expect_budget_reject canonical_plugin not-an-integer "artifact byte size is not an integer"
expect_budget_reject standalone_compatibility -1 "artifact byte size must be non-negative"

for role in canonical_plugin standalone_compatibility; do
  # Revision 11 keeps independent caps and the full reserve.
  case "$role" in
    canonical_plugin) cap=917504 ;;
    standalone_compatibility) cap=917504 ;;
  esac
  limit=$((cap - 2000))
  bash "$checker" --check-budget-size "$role" "$limit"
  expect_budget_reject "$role" "$((limit + 1))" "required reserve"
  expect_budget_reject "$role" "$cap" "required reserve"
  expect_budget_reject "$role" "$((cap + 1))" "exceeds reviewed cap"
done

python - <<'PY'
import hashlib
import importlib.util
import json
from pathlib import Path

contract = json.loads(Path("package/implementaudit-package.json").read_text())
approval = contract["budget_revision"]["owner_approval"]
observed = hashlib.sha256(Path(approval["path"]).read_bytes()).hexdigest()
if observed != approval["sha256"]:
    raise SystemExit("source owner approval bytes differ from the reviewed declaration")
if hashlib.sha256(Path("package/budgets/r0039-v2-owner-approval.md").read_bytes()).hexdigest() != "c5575774aae04aeb65de98390831e76c9971da570dc60f0b4eadad2aa2da1582":
    raise SystemExit("historical revision 2 approval changed")
if hashlib.sha256(Path("package/budgets/r003a-v3-owner-approval.md").read_bytes()).hexdigest() != "21e1affebd7de32a91e578a601671efd1c1acdd8a06df2074eda287e0c9cf0d1":
    raise SystemExit("historical revision 3 approval changed")
spec = importlib.util.spec_from_file_location("historical_package_contract", "scripts/package-contract.py")
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
historical = {"budgets": contract["budget_history"]["2"]}
for role in ("canonical_plugin", "standalone_compatibility"):
    owner.enforce_budget_size(historical, role, 391216)
    for size, reason in ((391217, "required reserve"), (393216, "required reserve"),
                         (393217, "exceeds reviewed cap")):
        try:
            owner.enforce_budget_size(historical, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical budget refusal changed")
        else:
            raise SystemExit("historical revision 2 failure became a pass")
historical = {"budgets": contract["budget_history"]["3"]}
for role in ("canonical_plugin", "standalone_compatibility"):
    owner.enforce_budget_size(historical, role, 456752)
    for size, reason in ((456753, "required reserve"), (458752, "required reserve"),
                         (458753, "exceeds reviewed cap"), (552490, "exceeds reviewed cap")):
        try:
            owner.enforce_budget_size(historical, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical revision 3 refusal changed")
        else:
            raise SystemExit("historical revision 3 failure became a pass")
if hashlib.sha256(Path("package/budgets/pr255-v4-owner-approval.md").read_bytes()).hexdigest() != "e4af32dc219e8c041d62170b960cdb465f0cdfebdb7e414d0f45b7726cc31488":
    raise SystemExit("revision 4 approval changed")
if hashlib.sha256(Path("package/budgets/pr255-v5-owner-approval.md").read_bytes()).hexdigest() != "9cce88d8d9822c42fcaa485ffbb8a82cf9b53256c93ca926969448d3affc1538":
    raise SystemExit("historical revision 5 approval changed")
if hashlib.sha256(Path("package/budgets/pr255-v6-owner-approval.md").read_bytes()).hexdigest() != "473e69644d4ff99d125c9569971c87cc8c90d0510a6991eed35ef00bf7e80b86":
    raise SystemExit("historical revision 6 approval changed")
for role in contract["budget_history"]["4"]:
    prior = {"budgets": contract["budget_history"]["4"]}
    owner.enforce_budget_size(prior, role, 587824)
    try:
        owner.enforce_budget_size(prior, role, 587825)
    except owner.ContractError as error:
        assert "required reserve" in str(error)
    else:
        raise SystemExit("historical revision 4 failure became a pass")
historical_v5 = {"budgets": contract["budget_history"]["5"]}
for role, limit in (("canonical_plugin", 588584), ("standalone_compatibility", 587824)):
    owner.enforce_budget_size(historical_v5, role, limit)
    try:
        owner.enforce_budget_size(historical_v5, role, limit + 1)
    except owner.ContractError as error:
        if "required reserve" not in str(error):
            raise SystemExit("historical revision 5 refusal changed")
    else:
        raise SystemExit("historical revision 5 failure became a pass")
if hashlib.sha256(Path("package/budgets/dg18-v7-owner-approval.md").read_bytes()).hexdigest() != "d055e1ab3d0c97fcbe1e4ada5dbdd61f56e00c71980819475953ca86d5923e30":
    raise SystemExit("historical revision 7 approval changed")
if hashlib.sha256(Path("package/budgets/dg18-v8-owner-approval.md").read_bytes()).hexdigest() != "d3be0c8865dd4616dc8d8e7b8c2576f528233504d1c0ec614780093f79ab5b8c":
    raise SystemExit("historical revision 8 approval changed")
if hashlib.sha256(Path("package/budgets/dg18-v9-owner-approval.md").read_bytes()).hexdigest() != "a07cc0ac853e011d4c99f49ef6101e1f4ec035e3d0b2fb718e9e573e7cb0dfe2":
    raise SystemExit("historical revision 9 approval changed")
if hashlib.sha256(Path("package/budgets/dg18-v10-owner-approval.md").read_bytes()).hexdigest() != "9891f13214e09a2ba3153aa27bb8a8bd5bb7b561a7457271b0c28399c1ddc5a6":
    raise SystemExit("historical revision 10 approval changed")
historical_v10 = {"budgets": contract["budget_history"]["10"]}
for role in ("canonical_plugin", "standalone_compatibility"):
    owner.enforce_budget_size(historical_v10, role, 849968)
    cases = [(849969, "required reserve"), (851968, "required reserve"),
             (851969, "exceeds reviewed cap")]
    if role == "canonical_plugin":
        cases.append((911177, "exceeds reviewed cap"))
    if role == "standalone_compatibility":
        cases.append((906438, "exceeds reviewed cap"))
    for size, reason in cases:
        try:
            owner.enforce_budget_size(historical_v10, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical revision 10 refusal changed")
        else:
            raise SystemExit("historical revision 10 failure became a pass")
historical_v9 = {"budgets": contract["budget_history"]["9"]}
for role, cap in (("canonical_plugin", 851968), ("standalone_compatibility", 786432)):
    owner.enforce_budget_size(historical_v9, role, cap - 2000)
    for size, reason in ((cap - 1999, "required reserve"), (cap, "required reserve"),
                         (cap + 1, "exceeds reviewed cap")):
        try:
            owner.enforce_budget_size(historical_v9, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical revision 9 refusal changed")
        else:
            raise SystemExit("historical revision 9 failure became a pass")
historical_v8 = {"budgets": contract["budget_history"]["8"]}
for role in ("canonical_plugin", "standalone_compatibility"):
    owner.enforce_budget_size(historical_v8, role, 784432)
    for size, reason in ((784433, "required reserve"), (785225, "required reserve"),
                         (786432, "required reserve"), (786433, "exceeds reviewed cap")):
        try:
            owner.enforce_budget_size(historical_v8, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical revision 8 refusal changed")
        else:
            raise SystemExit("historical revision 8 failure became a pass")
historical_v7 = {"budgets": contract["budget_history"]["7"]}
for role in ("canonical_plugin", "standalone_compatibility"):
    owner.enforce_budget_size(historical_v7, role, 718896)
    for size, reason in ((718897, "required reserve"), (719987, "required reserve"),
                         (720896, "required reserve"), (720897, "exceeds reviewed cap"),
                         (724617, "exceeds reviewed cap")):
        try:
            owner.enforce_budget_size(historical_v7, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical revision 7 refusal changed")
        else:
            raise SystemExit("historical revision 7 failure became a pass")
historical_v6 = {"budgets": contract["budget_history"]["6"]}
for role in ("canonical_plugin", "standalone_compatibility"):
    owner.enforce_budget_size(historical_v6, role, 653360)
    for size, reason in ((653361, "required reserve"), (655360, "required reserve"),
                         (655361, "exceeds reviewed cap"), (672669, "exceeds reviewed cap")):
        try:
            owner.enforce_budget_size(historical_v6, role, size)
        except owner.ContractError as error:
            if reason not in str(error):
                raise SystemExit("historical revision 6 refusal changed")
        else:
            raise SystemExit("historical revision 6 failure became a pass")

PY

python fixtures/package-contract/installed_modes_test.py
python fixtures/package-contract/source_boundary_test.py

# Bounded compression reuse is a build-local optimization; fault and eviction
# controls use a declared unit provider, so this unit bank needs no zopfli.
python fixtures/package-contract/build_local_compression_test.py \
  --source "$repo_root" --out "$tmp/build-local-compression" --unit-provider

printf 'package-contract.test: ok\n'
