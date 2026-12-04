#!/usr/bin/env python3
"""Prepare a narrow public documentary projection outside the source worktree.

Proposal only: the root receives/reviews this generator before any target edit.
No Git, network, install, qualification, acceptance, or publication operation.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path


SOURCE_COMMIT = "cf4929b1cd059e0697c43edde7d5b8525b56462b"
SOURCE_TREE = "d08a09e76ff340429a750256af039af760f3f975"
PREFIX = "docs/research/native-receiving/law-current-20261203/"
GENERATOR = "project-durable-identities.py"
INPUTS = {
    "lean-map.json": (884697, "9776111378a4222e3660654a46e17774a3a6bbfcfb6f4e762a2d0b43525d4d92"),
    "waterfall-map.json": (864109, "e2cc7757873f131bd9db64139a0068dc6e4cd15085354ea3716c5e8b3dd662a2"),
    "PUBLIC-MANIFEST.json": (None, "108ac7c326cdc698742bd222eb88ca41e43eaae1a3c54e9f16a95d10db142af1"),
}
OUTPUTS = {
    "lean-map.json": (885737, "4fbdffed2017527b6dd2589561b04cf7c298eabd72c61a888e314ceb53540b81"),
    "waterfall-map.json": (864105, "284dc2a5387a8c7f1bc4f9862f2b0c0f12e5ca58a0af408d637245479272719c"),
}
LEAN_OLD = "Frozen 40/40, shared methodology-neutral R34 proportionality tail and cited public lineage; no Lean-specific runtime or ceremony. Not acceptance of later qualified current predicates."  # Historical author-summary input, retained as a precondition.
WATERFALL_OLD = "No live pressure or consequential exposure means no R34/R0022 artifact; a harmless reversible edit remains direct."  # Legacy spelling retained only as an exact input precondition.
WATERFALL_NEW = "No live pressure or consequential exposure means no R0022 artifact; a harmless reversible edit remains direct."


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-directory", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    source = args.source_directory.resolve()
    output = args.output_directory.resolve()
    require(source.is_dir(), "Source directory is absent")
    require(not output.exists(), "Output directory must be new; no overwrite is permitted")
    require(output != source and source not in output.parents, "Output must be outside the source directory")
    for ancestor in (source, *source.parents):
        if (ancestor / ".git").exists():
            require(output != ancestor and ancestor not in output.parents, "Output must be outside the source Git worktree")
            break

    original = {}
    for name, (size, sha) in INPUTS.items():
        data = (source / name).read_bytes()
        require(digest(data) == sha and (size is None or len(data) == size), "Pinned input mismatch: " + name)
        original[name] = json.loads(data)
        require(encode(original[name]) == data, "Unexpected serialization: " + name)

    lean = copy.deepcopy(original["lean-map.json"])
    require(len(lean) == 40 and len({row["id"] for row in lean}) == 40, "Lean population mismatch")
    for row in lean:
        receipt = row["historical_source"]["historical_receipt"]
        require(receipt["scope"] == LEAN_OLD, "Unexpected historical summary: " + row["id"])
        receipt["scope"] = "Historical receipt scope: " + LEAN_OLD
    lean_reversed = copy.deepcopy(lean)
    for row in lean_reversed:
        row["historical_source"]["historical_receipt"]["scope"] = LEAN_OLD
    require(lean_reversed == original["lean-map.json"], "Unexpected additional Lean change")

    waterfall = copy.deepcopy(original["waterfall-map.json"])
    matches = [(i, row) for i, row in enumerate(waterfall) if row["id"] == "EW-P033"]
    require(len(waterfall) == 38 and len(matches) == 1, "Waterfall population/identity mismatch")
    index, row = matches[0]
    require(row["discriminator"]["cheap_control"] == WATERFALL_OLD, "Unexpected current cheap control")
    row["discriminator"]["cheap_control"] = WATERFALL_NEW
    waterfall_reversed = copy.deepcopy(waterfall)
    waterfall_reversed[index]["discriminator"]["cheap_control"] = WATERFALL_OLD
    require(waterfall_reversed == original["waterfall-map.json"], "Unexpected additional Waterfall change")

    prepared = {"lean-map.json": encode(lean), "waterfall-map.json": encode(waterfall)}
    for name, (size, sha) in OUTPUTS.items():
        require((len(prepared[name]), digest(prepared[name])) == (size, sha), "Prospective identity mismatch: " + name)

    manifest = copy.deepcopy(original["PUBLIC-MANIFEST.json"])
    require(manifest["package_gate"] == "pending rebase onto main after PR #258 merges (revision 6)", "Package gate changed")
    transformations = [
        {
            "path": PREFIX + "lean-map.json",
            "input_commit": SOURCE_COMMIT,
            "input_tree": SOURCE_TREE,
            "input_sha256": INPUTS["lean-map.json"][1],
            "output_sha256": OUTPUTS["lean-map.json"][1],
            "replacements": 40,
            "json_pointers": ["/" + str(i) + "/historical_source/historical_receipt/scope" for i in range(40)],
            "row_ids": [row["id"] for row in lean],
            "transformation": "Prefix each existing historical receipt-scope summary with 'Historical receipt scope: '. Its complete prior wording, captured receipt identity and historical scope remain intact. No current statement is reclassified as historical.",
            "preservation": "Reversing only these40 prefixes restores the complete input JSON. All six historical crosswalk columns, current predicates, scientific sources, owner/consumer routes, controls, gates and qualifications are unchanged.",
        },
        {
            "path": PREFIX + "waterfall-map.json",
            "input_commit": SOURCE_COMMIT,
            "input_tree": SOURCE_TREE,
            "input_sha256": INPUTS["waterfall-map.json"][1],
            "output_sha256": OUTPUTS["waterfall-map.json"][1],
            "replacements": 1,
            "json_pointers": ["/" + str(index) + "/discriminator/cheap_control"],
            "row_ids": ["EW-P033"],
            "transformation": "Use the canonical R0022 identity in the current cheap-control sentence. The superseded bare legacy alias is removed; the live-pressure condition and direct harmless-edit control remain verbatim.",
            "preservation": "Reversing only this identity spelling restores the complete input JSON. All six historical crosswalk columns, current predicates, scientific sources, owner/consumer routes, other controls, gates and qualifications are unchanged.",
        },
    ]
    manifest["normalization"].extend(transformations)
    manifest["original_author_maps_and_manifest"] = (
        "Initial author dispositions, MANIFEST.json and PACKET.json remain historical snapshots. "
        "operative-rows.json retains its exact b82 input identities. The later transformations in normalization "
        "bridge those preserved original map identities to the current public_files identities; old hashes "
        "are not claims that the projected files are byte-identical. All636 historical crosswalk cells and "
        "all106 current scientific predicates remain unchanged. No new qualification, native observation, "
        "independent acceptance, integration or closure follows."
    )
    generator = Path(__file__).read_bytes()
    prepared[GENERATOR] = generator
    for name, data in prepared.items():
        manifest["public_files"][name] = {"bytes": len(data), "sha256": digest(data)}
    prepared["PUBLIC-MANIFEST.json"] = encode(manifest)

    output.mkdir(parents=True, exist_ok=False)
    for name, data in prepared.items():
        (output / name).write_bytes(data)
    print(json.dumps({
        "state": "PREPARED_PROJECTION_ONLY",
        "source_commit": SOURCE_COMMIT,
        "source_tree": SOURCE_TREE,
        "files": {name: {"bytes": len(data), "sha256": digest(data)} for name, data in prepared.items()},
        "authority": "No target write, qualification, publication or acceptance performed.",
    }, indent=2))


if __name__ == "__main__":
    main()
