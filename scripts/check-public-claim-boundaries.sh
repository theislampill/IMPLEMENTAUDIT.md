#!/usr/bin/env bash
set -euo pipefail

fail() {
  printf 'check-public-claim-boundaries: %s\n' "$*" >&2
  exit 1
}

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

if command -v python >/dev/null 2>&1; then
  py_cmd=(python)
elif command -v python3 >/dev/null 2>&1; then
  py_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  py_cmd=(py -3)
else
  fail "python, python3, or py -3 is required"
fi

"${py_cmd[@]}" <<'PY'
import hashlib
import os
import re
import sys
from pathlib import Path

blocked_dirs = {
    ".git",
    ".IMPLEMENTAUDIT",
    "dist",
    "docs/audits",
    "graphify-out",
    ".graphify",
    ".activegraph",
    "tmp",
    "temp",
}
binary_suffixes = {".png", ".jpg", ".jpeg", ".gif", ".zip", ".skill", ".ico", ".pdf"}

unsupported_claims = [
    ("verified " + "install", "host install verification claim requires current host evidence"),
    ("install " + "verified", "host install verification claim requires current host evidence"),
    ("marketplace " + "verified", "marketplace verification claim requires host evidence"),
    ("verified " + "marketplace", "marketplace verification claim requires host evidence"),
    ("auto-update", "auto-update claim requires a tested updater mechanism"),
    ("auto-updates", "auto-update claim requires a tested updater mechanism"),
    ("auto-install", "auto-install claim requires a tested installer/updater mechanism"),
    ("automatically update", "automatic update claim requires a tested updater mechanism"),
    ("universal host support", "universal host support claim requires host evidence"),
    ("published " + "package", "package publication claim requires release/publication evidence"),
    ("package publication " + "verified", "package publication claim requires release/publication evidence"),
    ("attestation " + "generated", "attestation claim requires an attestation artifact"),
    ("signed " + "release", "signing claim requires a signature artifact"),
    ("sbom " + "generated", "SBOM claim requires an SBOM artifact"),
    ("spdx " + "generated", "SPDX claim requires an SPDX artifact"),
    ("mit " + "license", "license claim requires a LICENSE file or owner-selected license evidence"),
    ("apache " + "license", "license claim requires a LICENSE file or owner-selected license evidence"),
]
stale_current_release_claims = [
    (
        "r0024 / #167 remains open and was not shipped or qualified in this release",
        "current release surfaces must not retain the pre-R0024 exclusion claim",
    ),
    (
        "do not replace bytes under an already-published tag",
        "release policy must preserve bounded owner-authorised same-identity correction",
    ),
    (
        "current release-gate-verified public release is `v0.3.3.0`",
        "current release claim must not pin the superseded v0.3.3.0 public release",
    ),
    (
        "release-gate verified live public release remains `v0.2.9.0`",
        "current release claim must not pin the prior public release",
    ),
    (
        "last release-gate verified live public release `v0.2.9.0`",
        "current release claim must not pin the prior public release",
    ),
    (
        "live public v0.2.9.0 release",
        "current release install example must not point at the prior public release",
    ),
    (
        "install-codex-from-release.sh --tag v0.2.9.0 --version 0.2.9",
        "current release install example must not point at the prior public release",
    ),
]
negative_context = (
    "do not claim",
    "does not claim",
    "must not",
    "do not",
    "does not",
    "does not claim",
    "not claim",
    "not automatically",
    "not auto-update",
    "no ",
    "without evidence",
    "unless actually",
    "unless tested",
    "not verified",
    "unverified",
    "is not a",
    "are not",
    "does not prove",
    "do not have",
    "rejected",
    "remains an owner decision",
)

if Path("LICENSE").exists():
    unsupported_claims = [
        item for item in unsupported_claims if "license claim" not in item[1]
    ]

active_claims = [(phrase, reason, "license claim" in reason)
                 for phrase, reason in unsupported_claims]
license_checks = any(license_rule for _, _, license_rule in active_claims)
failures = []

# W04 source-coupled public boundaries. These anchors are independent of the
# declarative projection fixture so source plus fixture co-mutation cannot turn
# a canonical-title, no-mode, or cheap-path reversal into a pass.
s3e_source_paths = {
    "s3e": Path("docs/portal/pages/research-lineage-s3e.html"),
    "css": Path("docs/portal/pages/research-lineage-evolved-css.html"),
    "reference-index": Path("docs/portal/pages/reference-index.html"),
}
s3e_source_anchors = {
    "canonical-title": (
        "s3e", "State Synthesis Substrate Engineering: Evolved-SSDDRFCSS"),
    "one-substrate-no-methodology-mode": (
        "s3e", "They do not create nine runtimes, selectable methodology modes, or a fixed ceremony."),
    "ordinary-work-cheap-path": (
        "css", "When one authoritative deterministic discriminator settles ordinary bounded work, use it and stop. No trigger means no added ceremony, record, or family machinery."),
    "current-package-projection-boundary": (
        "s3e", "The canonical plugin and standalone compatibility projections are mechanically checked independently; they are not literal member-for-member copies."),
    "reference-index-current-package-projection": (
        "reference-index", "independently checked package projections"),
}


def missing_s3e_source_anchors(text_by_owner):
    return [
        anchor_id for anchor_id, (owner, literal) in s3e_source_anchors.items()
        if owner not in text_by_owner or literal not in text_by_owner[owner]
    ]


s3e_source_text = {}
if any(not source.is_file() for source in s3e_source_paths.values()):
    failures.append("S³E public source owner is missing")
else:
    s3e_source_text = {
        key: source.read_text(encoding="utf-8")
        for key, source in s3e_source_paths.items()
    }
    missing = missing_s3e_source_anchors(s3e_source_text)
    if missing:
        failures.append(f"S³E public source anchor missing: {missing}")
    for anchor_id, (owner, literal) in s3e_source_anchors.items():
        mutated = dict(s3e_source_text)
        mutated[owner] = mutated[owner].replace(literal, "CORRUPTED", 1)
        if anchor_id not in missing_s3e_source_anchors(mutated):
            failures.append(f"S³E held-out source mutation false-passed: {anchor_id}")

stale_projection_patterns = (
    re.compile(r"\b\d+ archive members\b"),
    re.compile(r"\b\d+ Codex-installed payload files\b"),
    re.compile(r"\b\d+/\d+ package projection\b"),
)
for stale_projection_pattern in stale_projection_patterns:
    for owner, text in s3e_source_text.items():
        match = stale_projection_pattern.search(text)
        if match:
            failures.append(
                f"{s3e_source_paths[owner]}: stale package projection claim: "
                f"{match.group(0)}"
            )

readme_path = Path("README.md")
if not readme_path.is_file():
    failures.append("README.md is missing")
else:
    readme_flat = " ".join(readme_path.read_text(encoding="utf-8").split())
    required_public_tag_boundary = (
        "The published v0.4.0.0 public-tag command below installs the independently "
        "read-back standalone release asset"
    )
    if required_public_tag_boundary not in readme_flat:
        failures.append(
            "README.md: published public-tag guidance does not clearly separate "
            "the immutable release asset from a locally built source projection"
        )

# Proof-level discipline (#53, IA-PROOF-LEVELS): on active/current surfaces,
# verdict-class wording must carry a same-line proof-level qualification
# (docs/audits/RETENTION.md taxonomy PL1-PL7). docs/audits/archive/** is
# exempt history; docs/maintenance/** is retained historical rationale;
# claim-boundary negative fixtures are self-declared counter-examples.
proof_verdict_re = re.compile(
    r"\b(V0_\d+_\d+_\d+_[A-Z_]*PROVEN[A-Z_]*|PROVEN_WITH_WEAKNESSES|PROVEN|SURPASSED)\b"
)
proof_qualifier_re = re.compile(
    r"(?i)(proof[- ]level|\bPL[1-7]\b|source[- ]milestone|"
    r"structural (validation|evidence|only)|fixture[- ]demonstrat|"
    r"behaviorally observed|fresh-executor proven|not (yet )?(behaviorally|executor))"
)
proof_exempt_prefixes = (
    "docs/audits/archive/",
    "docs/maintenance/",
    "fixtures/claim-boundaries/negative-",
    "tests/claim-boundary-proof-levels.test.sh",
)


checksum_denial_pattern = re.compile(
    r"(?<!\w)" + re.escape(
        "checksums establish integrity; not signatures, provenance, marketplace "
        "installation or universal host support"
    ) + r"(?=\s*(?:[.|\"<]|$))",
    re.IGNORECASE,
)


def mask_explicit_denials(line):
    # Preserve exact historical wording without granting its negative context
    # to another claim. A complete denial ends at a sentence/cell/value boundary;
    # an extended affirmative statement must remain visible to the scanner.
    if "checksums establish integrity;" not in line.lower():
        return line
    return checksum_denial_pattern.sub("checksum integrity limitation", line)


scientific_example_patterns = tuple(
    re.compile(re.escape(clause), re.IGNORECASE)
    for clause in (
        "a buffer or control can have protective value even if it consumes resources. "
        "this defeats a universal rule, not every concrete waste reduction.",
        "a low-cost late text repair defeats an unrestricted exponential-cost claim.",
        "does rejected or delayed work reappear elsewhere at a rate that defeats the capacity bound?",
        "a deadline of 12 separates the two timing judgments, and a deadline of 10 defeats the constructed recovery.",
        "a single competent authorized actor can satisfy several logical conditions in a bounded model, "
        "while a binding separation requirement defeats that alternative.",
        "a visible service boundary can still share a resource pool whose exhaustion defeats the intended isolation.",
        "in the finite construction, the observed escape through shared capacity and control population "
        "defeats an independently stipulated common assumption about the seam.",
        "a signed release package can describe an unqualified binary; "
        "a qualified deployable candidate can rationally remain unexposed.",
    )
)


def mask_scientific_examples(line):
    # A permitted example must not provide a negative-context escape for a
    # separate signing, proof, installation or other claim on the same line.
    # Preserve all remaining text and inspect it with the original rules.
    lowered_line = line.lower()
    if "defeats" not in lowered_line and "signed release" not in lowered_line:
        return line
    for pattern in scientific_example_patterns:
        line = pattern.sub("scientific criterion statement", line)
    return line


# This received Apache-2.0 text accompanies only the pinned ScienceClaw
# sources. It is not the receiving repository's license selection. The digest
# comes from the retained upstream receipt, not a candidate-authored assertion
# that an arbitrary LICENSE path should escape claim checking.
received_license_path = Path(
    "docs/research/genealogy/supplements/memory-and-discovery/v1/evidence/"
    "fiber-report-checks/upstream/LICENSE"
)
received_license_sha256 = (
    "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"
)
received_license_exact = (
    received_license_path.is_file()
    and hashlib.sha256(received_license_path.read_bytes()).hexdigest()
    == received_license_sha256
)
received_rights_path = Path(
    "docs/research/genealogy/supplements/memory-and-discovery/v1/evidence/"
    "RIGHTS-AND-PROVENANCE.md"
)
received_license_attribution = (
    "They are unchanged files from **lamm-mit/ScienceClaw**, commit "
    "**`fd48c2fbe1f245abd1859a208edf6ec97cfb59a4`**, with CategoryScienceClaw "
    "attribution to **Fiona Y. Wang and collaborators**. "
).lower()
received_license_sentence = (
    "The exact original [Apache License, Version 2.0]"
    "(fiber-report-checks/upstream/LICENSE) is included."
).lower()


def mask_received_license_sentence(line):
    # Qualify only this exact attributed sentence on its received source path.
    # Other wording, including another claim on the same line, stays visible.
    return line.replace(
        received_license_attribution + received_license_sentence,
        received_license_attribution + "The pinned source-license text is included.",
    )


def check_proof_wording(path, text):
    posix = path.as_posix()
    if any(posix.startswith(prefix) for prefix in proof_exempt_prefixes):
        return
    # Every alternative of the pattern contains one of these two words.
    if ("PROVEN" not in text and "SURPASSED" not in text) or not proof_verdict_re.search(text):
        return
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not proof_verdict_re.search(line):
            continue
        claim_line = mask_scientific_examples(mask_explicit_denials(line))
        if not proof_verdict_re.search(claim_line):
            continue
        if proof_qualifier_re.search(claim_line):
            continue
        if any(context in claim_line.lower() for context in negative_context):
            continue
        failures.append(
            f"{posix}:{line_no}: verdict-class wording requires a same-line "
            f"proof-level qualification (docs/audits/RETENTION.md PL1-PL7): "
            f"{line.strip()[:100]}"
        )
portal_public_phrases = [
    ("complete glossary", "public portal must not frame runtime terminology as a glossary"),
    ("full terminology", "public portal must not frame runtime terminology as a glossary"),
    ("better " + "than x", "public portal must not frame capability as product-vs-product superiority"),
    ("beats every", "public portal must not frame capability as universal superiority"),
    ("defeats", "public portal must not frame capability as product-vs-product superiority"),
    ("sur" + "passes all", "public portal must not frame capability as universal superiority"),
]
current_reader_phrases = [
    ("three invocation shapes", "current reader docs must name four invocation shapes"),
    ("three valid invocation shapes", "current reader docs must name four invocation shapes"),
    ("three invocation modes", "current reader docs must name four invocation shapes"),
]
current_reader_paths = [
    Path("README.md"),
    Path("CONTRIBUTING.md"),
    Path("AGENTS.md"),
    Path("docs/portal/site.json"),
]
if Path("docs/portal/pages").is_dir():
    current_reader_paths.extend(
        p for p in sorted(Path("docs/portal/pages").rglob("*")) if p.is_file()
    )


def is_frozen_research_source(path):
    """Exact source material is evidence, not a live repository claim surface."""
    posix = path.as_posix()
    if not posix.startswith("docs/research/genealogy/"):
        return False
    return "/corpus/" in f"/{posix}" or posix.startswith(
        "docs/research/genealogy/method/source-prompts/"
    )

for path in current_reader_paths:
    if not path.is_file():
        continue
    try:
        text = path.read_text(encoding="utf-8").lower()
    except UnicodeDecodeError:
        continue
    for phrase, reason in current_reader_phrases:
        for line_no, line in enumerate(text.splitlines(), start=1):
            if phrase in line:
                failures.append(f"{path}:{line_no}: {reason}: {phrase}")

def scan_paths():
    for root, dirs, files in os.walk(".", followlinks=False):
        parent = Path(root)
        dirs[:] = sorted(
            child for child in dirs
            if child not in blocked_dirs
            and not (parent == Path("docs") and child == "audits")
            and not is_frozen_research_source(parent / child / "_")
        )
        for name in sorted(files):
            yield parent / name


for path in scan_paths():
    if not path.is_file():
        continue
    if path.as_posix() == "scripts/check-public-claim-boundaries.sh":
        continue
    if is_frozen_research_source(path):
        continue
    if len(path.parts) >= 2 and path.parts[0] == "docs" and path.parts[1] == "audits":
        continue
    if any(part in blocked_dirs for part in path.parts):
        continue
    if path.suffix.lower() in binary_suffixes:
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    lowered = text.lower()
    # Reuse each exact residual line across claim classes. Large normalized
    # research files do not need the same example matching repeated per rule.
    is_portal = len(path.parts) >= 3 and path.parts[0] == "docs" and path.parts[1] == "portal"
    need_portal = is_portal and any(p in lowered for p, _ in portal_public_phrases)
    need_active = any(p in lowered for p, _, _ in active_claims)
    if need_portal or need_active:
        claim_lines = [
            mask_scientific_examples(mask_explicit_denials(line))
            for line in lowered.splitlines()
        ]

    if need_portal:
        for phrase, reason in portal_public_phrases:
            if phrase not in lowered:
                continue
            for line_no, line in enumerate(claim_lines, start=1):
                # A historical criterion can be defeated without comparing
                # products. Preserve the source wording and inspect every other
                # claim, including another comparison on this same line.
                claim_line = line
                if phrase == "defeats":
                    # Exact scientific failure/criterion statements are not
                    # product comparisons. Mask only these clauses so a separate
                    # superiority claim on the same line remains detectable.
                    for scientific_clause in (
                        "establishes or defeats the scoped criterion",
                        "hidden code or vendor-specific behaviour defeats validation, "
                        "portability or operator understanding",
                        "uncertainty defeats actionability",
                        "a counterexample with a simpler adequate workflow defeats the universal claim",
                        "a necessary feedback loop or independent parallel activity "
                        "defeats the mandatory-serial claim",
                        "unrepresented correlation, regime change or model-form failure defeats the recommendation",
                        "compromise of a shared control plane defeats many controls",
                        "disclosure, reverse engineering, insider knowledge or widespread deployment defeats mechanisms whose safety rests on hidden design",
                        "rollback defeats remediation",
                        "encryption defeats recovery",
                        "common control plane defeats independence",
                        "one fault, or one fault plus an undetected latent condition, defeats required function.",
                        "size/checking overhead defeats distribution benefits.",
                    ):
                        claim_line = claim_line.replace(scientific_clause, "criterion discrimination")
                if phrase in claim_line:
                    failures.append(f"{path}:{line_no}: {reason}: {phrase}")

    raw_lines = None
    for phrase, reason in stale_current_release_claims:
        if phrase not in lowered:
            continue
        if raw_lines is None:
            raw_lines = lowered.splitlines()
        for line_no, line in enumerate(raw_lines, start=1):
            if phrase in line:
                failures.append(f"{path}:{line_no}: {reason}: {phrase}")

    if need_active:
        exempt = received_license_exact and path == received_license_path
        license_lines = claim_lines
        if license_checks and received_license_exact and path == received_rights_path:
            license_lines = [mask_received_license_sentence(line) for line in claim_lines]
        for phrase, reason, license_rule in active_claims:
            if phrase not in lowered:
                continue
            if license_rule and exempt:
                continue
            lines = license_lines if license_rule else claim_lines
            for line_no, claim_line in enumerate(lines, start=1):
                if phrase in claim_line and not any(context in claim_line for context in negative_context):
                    failures.append(f"{path}:{line_no}: {reason}: {phrase}")

    check_proof_wording(path, text)

# Active audit surfaces: INDEX.md and RETENTION.md are current/active pages
# (only docs/audits/archive/** is exempt history) — the proof-wording rule
# applies to them even though the legacy claim scans skip docs/audits.
for extra in (Path("docs/audits/INDEX.md"), Path("docs/audits/RETENTION.md")):
    if extra.is_file():
        check_proof_wording(extra, extra.read_text(encoding="utf-8"))

if failures:
    raise SystemExit("\n".join(failures))

sys.stdout.write("check-public-claim-boundaries: ok\n")
PY
