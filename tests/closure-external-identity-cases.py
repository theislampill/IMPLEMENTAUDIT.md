#!/usr/bin/env python3
"""Inert records exercise the shipped external-identity/checked-return owner.

Only the native local checker is executed. Stored gh commands and operation
blocks are test data; these controls perform no external mutation or readback.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "skills/implementaudit/scripts/check-closure-surface.sh"
DEST = "github.com/example/project"
ISSUE = {"state": "CLOSED", "number": 207, "url": "https://github.com/example/project/issues/207"}
MUTATION = f"gh issue close 207 --repo {DEST}"
QUERY = f"gh issue view 207 --json state,number,url --repo {DEST}"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def changed(value, **updates):
    return {**value, **updates}


def python_call(argv, **keywords):
    return "subprocess.run(" + repr(argv) + ", capture_output=True" + "".join(
        f", {key}={value!r}" for key, value in keywords.items()
    ) + ")"


CASES = []


def case(name, expected, **options):
    CASES.append((name, expected, options))


case("matched-direct", 0)
case("repository-case-normalization", 0, mutation=MUTATION.replace(DEST, "GitHub.COM/Example/Project"),
     grant={"host": "GITHUB.COM", "repository": "EXAMPLE/PROJECT"})
case("foreign-query-repository", 1, query=QUERY.replace("example/project", "example/other"),
     payload=changed(ISSUE, url=ISSUE["url"].replace("example/project", "example/other")))
case("foreign-query-host", 1, query=QUERY.replace("github.com", "other.invalid"),
     payload=changed(ISSUE, url=ISSUE["url"].replace("github.com", "other.invalid")))
case("foreign-object-repository", 1, payload=changed(ISSUE, url=ISSUE["url"].replace("project", "other")))
case("foreign-object-host", 1, payload=changed(ISSUE, url=ISSUE["url"].replace("github.com", "other.invalid")))
case("foreign-grant-repository", 1, grant={"repository": "example/other"})
case("foreign-grant-host", 1, grant={"host": "other.invalid"})
case("allowed-host-alternative", 0, grant={"host": "enterprise.invalid|github.com"})
case("allowed-repository-alternative", 0, grant={"repository": "example/other|example/project"})
case("normalized-literal-alternatives", 0, grant={"host": "OTHER.INVALID|GITHUB.COM", "repository": "Example/Other|EXAMPLE/PROJECT"})
case("outside-host-alternatives", 1, grant={"host": "enterprise.invalid|other.invalid"})
case("outside-repository-alternatives", 1, grant={"repository": "example/other|example/third"})
case("missing-destination-bindings", 1, grant={"binds": "target_kind,target_id"})
case("missing-host-grant", 1, grant={"host": None})
case("extra-bound-value-remains-unknown", 1,
     grant={"binds": "host,repository,target_kind,target_id,region", "region": "west"})
case("bound-action-preserved", 0, grant={"binds": "host,repository,target_kind,target_id,action"})
case("wrong-authorized-action", 1, grant={"action": "reopen"})
case("missing-repository-context", 1, mutation="gh issue close 207")
case("hostless-selector-unresolved", 1, mutation="gh issue close 207 --repo example/project")
case("ambient-context-is-not-evidence", 1, mutation="gh issue close 207",
     environment={"GH_HOST": "github.com", "GH_REPO": "example/project"})
case("literal-host-context", 0, mutation="GH_HOST=github.com gh issue close 207 --repo example/project")
case("literal-full-repo-context", 0, mutation=f"GH_REPO={DEST} gh issue close 207")
case("literal-host-and-repo-context", 0, mutation="GH_HOST=github.com GH_REPO=example/project gh issue close 207")
case("explicit-selector-beats-defaults", 0,
     mutation=f"GH_HOST=other.invalid GH_REPO=bad/other gh issue close 207 --repo {DEST}")
case("conflicting-repo-selectors", 1, mutation=MUTATION + " -R github.com/example/other")
case("missing-selector-value", 1, mutation="gh issue close 207 --repo")
case("dynamic-shell-context", 1, mutation='GH_REPO="$SELECTED" gh issue close 207')
case("body-is-not-selector", 1, mutation="gh issue close 207 --comment '--repo github.com/example/project'")
case("quoted-selector-looking-body", 0, mutation=MUTATION + " --comment '--repo github.com/foreign/repository'")
case("literal-currency-body", 0, mutation=MUTATION + " --comment 'cost $10'")
case("active-body-substitution", 1, mutation=MUTATION + ' --comment "$(gh issue close 208)"')
case("explicit-object-url", 0, mutation=f"gh issue close {ISSUE['url']}",
     query=f"gh issue view {ISSUE['url']} --json state,number,url")
case("url-versus-selector-conflict", 1,
     mutation=f"gh issue close {ISSUE['url']} --repo github.com/example/other")
case("short-repository-option", 0, mutation=MUTATION.replace("--repo", "-R"))
case("equals-repository-option", 0, mutation=MUTATION.replace("--repo ", "--repo="))

PY_MUT = python_call(["gh", "issue", "close", "207", "--repo", DEST])
PY_QUERY = python_call(["gh", "issue", "view", "207", "--json", "state,number,url", "--repo", DEST])
case("literal-python-record", 0, runner="python", mutation=PY_MUT, query=PY_QUERY)
case("literal-python-env", 0, runner="python", query=PY_QUERY,
     mutation=python_call(["gh", "issue", "close", "207"], env={"GH_HOST": "github.com", "GH_REPO": "example/project"}))
case("unresolved-python-env", 1, runner="python", query=PY_QUERY,
     mutation=PY_MUT.replace(", capture_output=True", ", capture_output=True, env=os.environ"))
case("literal-powershell-context", 0, runner="powershell",
     mutation="$env:GH_HOST='github.com'; $env:GH_REPO='example/project'; & gh issue close 207",
     query="& " + QUERY)
case("quoted-powershell-executable", 0, runner="powershell", mutation=MUTATION.replace("gh", '& "gh"', 1), query="& " + QUERY)

API_QUERY = "gh api repos/example/project/issues/207 --hostname github.com"
case("raw-api-object", 0, query=API_QUERY,
     payload=changed(ISSUE, repository_url="https://api.github.com/repos/example/project"))
case("identity-jq-api-object", 0, query=API_QUERY + " --jq .")
case("public-api-url", 0, query="gh api https://api.github.com/repos/example/project/issues/207")
case("api-literal-host-context", 0, query="GH_HOST=github.com gh api repos/example/project/issues/207")
case("api-host-unresolved", 1, query="gh api repos/example/project/issues/207")
case("api-conflicting-host", 1, query="gh api https://api.github.com/repos/example/project/issues/207 --hostname other.invalid")
case("ghes-api", 0, mutation=MUTATION.replace("github.com", "git.example.invalid"),
     query="gh api https://git.example.invalid/api/v3/repos/example/project/issues/207",
     payload=changed(ISSUE, url="https://git.example.invalid/example/project/issues/207"),
     grant={"host": "git.example.invalid"})
case("public-host-ghes-route", 1, query="gh api https://github.com/api/v3/repos/example/project/issues/207")
case("descendant-api-path", 1, query=API_QUERY.replace("issues/207", "issues/207/comments"))
case("suffix-api-bait", 1, query=API_QUERY.replace("repos/example/project/issues/207", "junk/repos/example/project/issues/207"))
case("api-write-option", 1, query=API_QUERY + " --method PATCH")
case("api-data-option", 1, query=API_QUERY + " -f state=closed")
case("api-chained-mutation", 1, query=API_QUERY + "; gh issue close 208")
for flag in ("--paginate", "--slurp", "--include", "--verbose"):
    case("api-envelope-" + flag[2:], 1, query=API_QUERY + " " + flag)
case("api-scalar-projection", 1, query=API_QUERY + " --jq .state")
case("api-fabricated-object", 1, query=API_QUERY + " --jq '{state: \"CLOSED\", number:207}'")
case("api-template", 1, query=API_QUERY + " --template '{{.state}}'")
case("text-view-is-not-json", 1, query=f"gh issue view 207 --repo {DEST}")
case("browser-is-not-json", 1, query=QUERY + " --web")
case("state-only-projection", 1, query=QUERY.replace("state,number,url", "state"))
case("number-omitted-from-query", 1, query=QUERY.replace("state,number,url", "state,url"))
case("url-omitted-from-query", 1, query=QUERY.replace("state,number,url", "state,number"))
case("checked-field-omitted-from-query", 1, query=QUERY.replace("state,number,url", "number,url"))
case("duplicate-json-fields", 1, query=QUERY.replace("state,number,url", "state,number,url,url"))
case("undeclared-object-fields", 1, payload=changed(ISSUE, html_url=ISSUE["url"]))
case("direct-identity-jq", 0, query=QUERY + " --jq .")
case("direct-fabricated-json", 1, query=QUERY + " --jq '{state: \"CLOSED\"}'")
case("missing-returned-url", 1, payload={"state": "CLOSED", "number": 207})
case("missing-returned-number", 1, payload={"state": "CLOSED", "url": ISSUE["url"]})
case("wrong-returned-number", 1, payload=changed(ISSUE, number=208))
case("wrong-returned-url-number", 1, payload=changed(ISSUE, url=ISSUE["url"].replace("207", "208")))
case("wrong-returned-kind", 1, payload=changed(ISSUE, url=ISSUE["url"].replace("issues", "pull")))
case("conflicting-repository-url", 1, query=API_QUERY,
     payload=changed(ISSUE, repository_url="https://api.github.com/repos/example/other"))
case("conflicting-html-url", 1, query=API_QUERY,
     payload=changed(ISSUE, html_url="https://github.com/example/other/issues/207"))
for label, bad_url in {
    "port-zero": "https://github.com:0/example/project/issues/207",
    "port-empty": "https://github.com:/example/project/issues/207",
    "port-443": "https://github.com:443/example/project/issues/207",
    "userinfo": "https://somebody@github.com/example/project/issues/207",
    "empty-userinfo": "https://@github.com/example/project/issues/207",
    "query": ISSUE["url"] + "?state=closed",
    "fragment": ISSUE["url"] + "#details",
    "descendant": ISSUE["url"] + "/comments",
    "scheme": ISSUE["url"].replace("https:", "http:"),
}.items():
    case("returned-url-" + label, 1, payload=changed(ISSUE, url=bad_url))

PR = changed(ISSUE, url="https://github.com/example/project/pull/207")
case("matched-pr", 0, kind="pr", action="merge", payload=PR,
     mutation=f"gh pr merge 207 --repo {DEST}", query=f"gh pr view 207 --json state,number,url --repo {DEST}")
RELEASE = {"tagName": "v1.2.3", "url": "https://github.com/example/project/releases/tag/v1.2.3"}
REL_QUERY = f"gh release view v1.2.3 --json tagName,url --repo {DEST}"
REL_MUT = f"gh release edit v1.2.3 --repo {DEST}"
case("matched-release", 0, kind="release", action="edit", target="v1.2.3", field="tagName", payload=RELEASE, mutation=REL_MUT, query=REL_QUERY)
for boolean in ("--draft", "--draft=false", "--latest=true", "--prerelease"):
    case("release-boolean-" + boolean[2:], 0, kind="release", action="edit", target="v1.2.3", field="tagName", payload=RELEASE,
         mutation=REL_MUT + " " + boolean, query=REL_QUERY)
API_RELEASE = changed(RELEASE, apiUrl="https://api.github.com/repos/example/project/releases/321", databaseId=321)
API_REL_QUERY = REL_QUERY.replace("tagName,url", "tagName,url,apiUrl,databaseId")
case("release-apiurl-matched", 0, kind="release", action="edit", target="v1.2.3", field="tagName", payload=API_RELEASE, mutation=REL_MUT, query=API_REL_QUERY)
case("release-apiurl-foreign", 1, kind="release", action="edit", target="v1.2.3", field="tagName",
     payload=changed(API_RELEASE, apiUrl=API_RELEASE["apiUrl"].replace("project", "other")), mutation=REL_MUT, query=API_REL_QUERY)
case("release-apiurl-wrong-number", 1, kind="release", action="edit", target="v1.2.3", field="tagName",
     payload=changed(API_RELEASE, databaseId=322), mutation=REL_MUT, query=API_REL_QUERY)
case("release-apiurl-without-web-url", 0, kind="release", action="edit", target="v1.2.3", field="tagName",
     payload={key: value for key, value in API_RELEASE.items() if key != "url"}, mutation=REL_MUT,
     query=API_REL_QUERY.replace("tagName,url,apiUrl,databaseId", "tagName,apiUrl,databaseId"))
case("release-distinct-node-id", 0, kind="release", action="edit", target="v1.2.3", field="tagName",
     payload=changed(API_RELEASE, id="RE_opaque_node_identifier"), mutation=REL_MUT,
     query=API_REL_QUERY.replace("databaseId", "databaseId,id"))
case("release-conflicting-numeric-id", 1, kind="release", action="edit", target="v1.2.3", field="tagName",
     payload=changed(API_RELEASE, id=322), mutation=REL_MUT, query=API_REL_QUERY.replace("databaseId", "databaseId,id"))
case("encoded-label-component", 0, kind="label", action="create", target="scope/triage", field="name",
     mutation=f"gh label create scope/triage --repo {DEST}",
     query="gh api repos/example/project/labels/scope%2Ftriage --hostname github.com",
     payload={"name": "scope/triage", "url": "https://api.github.com/repos/example/project/labels/scope%2Ftriage"})

CAPTURE = 'r = subprocess.run(["gh", "issue", "close", "207"], capture_output=True)'
case("original-unchecked-python", 1, block=("python", CAPTURE))
case("python-same-result-guard", 0, block=("python", CAPTURE + '\nif r.returncode:\n    raise RuntimeError("failed")'))
case("python-result-method", 0, block=("python", CAPTURE + "\nr.check_returncode()"))
case("python-intrinsic-check", 0, block=("python", CAPTURE.replace("capture_output=True", "capture_output=True, check=True")))
case("python-unrelated-result", 1, block=("python", CAPTURE + '\nif other.returncode:\n    raise RuntimeError("failed")'))
case("python-status-reset", 1, block=("python", CAPTURE + '\nr.returncode = 0\nif r.returncode:\n    raise RuntimeError("failed")'))
case("python-print-only", 1, block=("python", CAPTURE + '\nif r.returncode:\n    print("failed")'))
case("python-swallowed-failure", 1, block=("python", 'try:\n    ' + CAPTURE.replace("capture_output=True", "capture_output=True, check=True") + '\nexcept Exception:\n    pass'))
case("python-comment-separated-prefix", 1, block=("python", 'r = subprocess.run(["gh", # original command\n"issue", "close", "207"], capture_output=True)'))
case("python-shell-string", 1, block=("python", 'r = subprocess.run("gh issue close 207", shell=True, capture_output=True)'))
case("python-dynamic-verb", 1, block=("python", 'verb = "close"\nr = subprocess.run(["gh", "issue", verb, "207"], capture_output=True)'))
case("python-dynamic-executable", 1, block=("python", 'executable = "gh"\nr = subprocess.run([executable, "issue", "close", "207"], capture_output=True)'))
EDIT_LOOP = 'for n in [207, 208]:\n    r = subprocess.run(["gh", "issue", "edit", str(n), "--title", "Revised"], capture_output=True)\n    if r.returncode:\n        print("FAIL", n, r.stderr[:150])\n        break'
case("original-checked-edit-loop", 0, block=("python", EDIT_LOOP))
case("unchecked-edit-loop", 1, block=("python", EDIT_LOOP.split("\n    if r.returncode:")[0]))
case("powershell-unchecked-suppressed", 1, block=("powershell", "& gh issue close 207 *> $null"))
PS_GUARD = '\nif ($LASTEXITCODE -ne 0) { throw "mutation failed" }'
case("powershell-immediate-check", 0, block=("powershell", "& gh issue close 207 *> $null" + PS_GUARD))
case("powershell-quoted-executable-checked", 0, block=("powershell", '& "gh" issue close 207 *> $null' + PS_GUARD))
case("powershell-quoted-executable-unchecked", 1, block=("powershell", '& "gh" issue close 207 *> $null'))
case("powershell-same-line-reset", 1, block=("powershell", "& gh issue close 207; $LASTEXITCODE = 0" + PS_GUARD))
case("powershell-same-line-native-call", 1, block=("powershell", "& gh issue close 207; cmd /c exit 0" + PS_GUARD))
case("powershell-intervening-native-call", 1, block=("powershell", "& gh issue close 207\ncmd /c exit 0" + PS_GUARD))
case("unsupported-bash-operation-block", 1, block=("bash", "gh issue close 207 >/dev/null\ntrue"))
case("record-only-retains-reported-exit-ceiling", 0, runner="python", mutation=PY_MUT, query=PY_QUERY)
case("ordinary-source", 0, raw="claim: source | surface: source | status: verified | evidence-surface: source\n")
case("legacy-api", 0, raw="claim: legacy | surface: api | status: verified | evidence-surface: api\n")


def materialize(directory, options):
    if "raw" in options:
        return options["raw"]
    kind, target = options.get("kind", "issue"), options.get("target", "207")
    action, field = options.get("action", "close"), options.get("field", "state")
    grant = {
        "source": "owner-message:inert-destination-control", "issued_at": "2026-12-07",
        "grant_quote": "Authorize this synthetic record only; no external execution.",
        "scope": "inert-destination-control", "lifecycle": "standing-authorization",
        "action": action, "binds": "host,repository,target_kind,target_id",
        "host": "github.com", "repository": "example/project", "target_kind": kind, "target_id": target,
    }
    grant.update(options.get("grant", {}))
    grant_data = "".join(f"{key}: {value}\n" for key, value in grant.items() if value is not None).encode()
    (directory / "auth.txt").write_bytes(grant_data)
    payload = options.get("payload", ISSUE)
    payload_data = (json.dumps(payload, separators=(",", ":")) + "\n").encode()
    (directory / "readback.json").write_bytes(payload_data)
    scalar = payload.get(field, "CLOSED")
    record = (
        "claim: external | surface: api | property: behavioral | status: verified | evidence-surface: api | external-kind: mutation | external-mutation-record: operation | external-authorization-grant: grant\n"
        f"external-mutation-record: operation | runner: {options.get('runner', 'bash')} | target-kind: {kind} | target-id: {target} | mutation-command: {options.get('mutation', MUTATION)} | mutation-exit: 0 | mutation-evidence: original-operation | readback-command: {options.get('query', QUERY)} | readback-exit: 0 | readback-file: readback.json | readback-sha256: {digest(payload_data)} | readback-field: {field} | expected-value: {scalar} | observed-value: {scalar} | readback-evidence: independent-readback\n"
        f"external-authorization-grant: grant | record-file: auth.txt | record-sha256: {digest(grant_data)}\n"
    )
    if "block" in options:
        language, code = options["block"]
        record += f"\n```{language}\n{code}\n```\n"
    return record


def main():
    names = [name for name, _, _ in CASES]
    assert len(names) == len(set(names))
    with tempfile.TemporaryDirectory(prefix="implementaudit-external-cases-") as raw:
        parent = Path(raw)
        for name, expected, options in CASES:
            directory = parent / name
            directory.mkdir()
            record = directory / "record.md"
            record.write_text(materialize(directory, options), encoding="utf-8")
            result = subprocess.run(["bash", str(CHECKER), str(record)], cwd=ROOT,
                                    env={**os.environ, **options.get("environment", {})},
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if result.returncode != expected:
                raise SystemExit(f"closure-external-identity-cases: {name}: expected {expected}, got {result.returncode}\n{result.stdout}")
    print(f"closure-external-identity-cases: ok ({len(CASES)} inert destination/checked-return controls)")


if __name__ == "__main__":
    main()
