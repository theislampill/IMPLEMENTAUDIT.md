"""Focused source-license claim controls, invoked by docs-portal.test.sh.

Use the actual pinned license and rights receipt. Fixtures run the real checker
with its existing public anchors; they do not replay scientific code or modify
the received evidence. The positive oracle is attributed external source, while
the negative oracle is an unsupported current-repository or capability claim.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


SOURCE_ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = Path(
    "docs/research/genealogy/supplements/memory-and-discovery/v1/evidence"
)
LICENSE_PATH = EVIDENCE / "fiber-report-checks/upstream/LICENSE"
RIGHTS_PATH = EVIDENCE / "RIGHTS-AND-PROVENANCE.md"
ANCHORS = (
    "scripts/check-public-claim-boundaries.sh",
    "README.md",
    "docs/portal/pages/research-lineage-s3e.html",
    "docs/portal/pages/research-lineage-evolved-css.html",
    "docs/portal/pages/reference-index.html",
)


def main() -> None:
    license_bytes = (SOURCE_ROOT / LICENSE_PATH).read_bytes()
    rights_text = (SOURCE_ROOT / RIGHTS_PATH).read_text(encoding="utf-8")
    receipt = json.loads((SOURCE_ROOT / EVIDENCE /
                          "fiber-report-checks/upstream-rights-receipt.json").read_text())
    assert receipt["repository"] == "lamm-mit/scienceclaw"
    assert receipt["commit"] == "fd48c2fbe1f245abd1859a208edf6ec97cfb59a4"
    assert len(license_bytes) == receipt["license"]["bytes"] == 11357
    blob = hashlib.sha1(b"blob " + str(len(license_bytes)).encode() + b"\0" + license_bytes).hexdigest()
    assert blob == receipt["license"]["git_blob_sha"] == "261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64"
    assert hashlib.sha256(license_bytes).hexdigest() == (
        "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"
    )

    # Assemble adverse text so the fixture source itself makes no such claims.
    apache = "Apache " + "License"
    mit = "MIT " + "License"
    attribution = (
        "They are unchanged files from **lamm-mit/ScienceClaw**, commit "
        "**`fd48c2fbe1f245abd1859a208edf6ec97cfb59a4`**, with CategoryScienceClaw "
        "attribution to **Fiona Y. Wang and collaborators**. "
    )
    title_sentence = (
        f"The exact original [{apache}, Version 2.0]"
        "(fiber-report-checks/upstream/LICENSE) is included."
    )
    clause = attribution + title_sentence
    assert clause in rights_text
    assert "**No new license is selected for this supplement or the receiving repository.**" in rights_text

    cases = []

    def add(name, *, source=license_bytes, rights=rights_text, extras=None,
            allowed=False, reason="license claim", failure_path=RIGHTS_PATH):
        cases.append((name, source, rights, extras or {}, allowed, reason, str(failure_path)))

    add("unchanged source anchors without this supplement", source=None, rights=None, allowed=True)
    add("exact received source license and complete attribution", allowed=True)
    add("missing source license", source=None)
    add("tampered source license", source=license_bytes.replace(b"Version 2.0", b"Version 9.9", 1))
    add("truncated source license", source=license_bytes[:-20])

    other_license = EVIDENCE / "other-upstream/LICENSE"
    add("same license at an unqualified path", extras={other_license: license_bytes},
        failure_path=other_license)
    ordinary = Path("docs/reviews/source-license-claim-control.md")
    for name in (apache, mit):
        add("ordinary repository license assertion " + name,
            extras={ordinary: f"This repository uses the {name}.\n"}, failure_path=ordinary)
    readme = (SOURCE_ROOT / "README.md").read_text(encoding="utf-8")
    add("global entry license assertion", extras={Path("README.md"):
        readme + f"\nThis repository uses the {apache}.\n"}, failure_path="README.md")
    add("same attributed clause at an unqualified documentation path",
        extras={ordinary: clause + "\n"}, failure_path=ordinary)

    extra_license = f"This repository uses the {apache}."
    add("same-line extra license after attribution",
        rights=rights_text.replace(clause, clause + " " + extra_license))
    add("same-line extra license before attribution",
        rights=rights_text.replace(clause, extra_license + " " + clause))
    add("source attribution changed to receiving repository",
        rights=rights_text.replace(attribution, "These are the receiving repository's files. "))
    add("source title sentence changed to a repository assertion",
        rights=rights_text.replace(title_sentence,
            f"This repository uses [{apache}, Version 2.0](fiber-report-checks/upstream/LICENSE)."))

    for claim, reason in (
        ("This package has a verified " + "install.", "host install verification claim"),
        ("This is a signed " + "release.", "signing claim"),
        ("This capability is PRO" + "VEN.", "verdict-class wording"),
    ):
        add("different claim after attributed source: " + reason,
            rights=rights_text.replace(clause, clause + " " + claim), reason=reason)
        add("different claim before attributed source: " + reason,
            rights=rights_text.replace(clause, claim + " " + clause), reason=reason)

    failures = []
    with tempfile.TemporaryDirectory(prefix="source-license-claims-") as directory:
        for number, (name, source, rights, extras, allowed, reason, failure_path) in enumerate(cases, 1):
            fixture_root = Path(directory) / str(number)
            for relative in ANCHORS:
                target = fixture_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE_ROOT / relative, target)
            payloads = dict(extras)
            if source is not None:
                payloads[LICENSE_PATH] = source
            if rights is not None:
                payloads[RIGHTS_PATH] = rights
            for relative, data in payloads.items():
                target = fixture_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
            result = subprocess.run(
                ["bash", "scripts/check-public-claim-boundaries.sh"],
                cwd=fixture_root, capture_output=True, text=True,
            )
            if (result.returncode == 0) != allowed:
                failures.append((name, result.returncode, result.stdout, result.stderr))
            elif not allowed and not any(
                line.startswith(failure_path + ":") and reason in line
                for line in result.stderr.splitlines()
            ):
                failures.append((name, "wrong failure boundary", result.stderr))
    assert not failures, failures
    print(f"public source-license claim controls: {len(cases)} passed")


if __name__ == "__main__":
    main()
