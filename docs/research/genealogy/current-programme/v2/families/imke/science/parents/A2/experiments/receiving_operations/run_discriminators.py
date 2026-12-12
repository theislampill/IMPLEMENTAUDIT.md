"""Original W03 finite constructions; standard library only.

These are author constructions, not reproductions of Bonatti's module extractor,
an IEEE component-ranking algorithm, or a general critical-pair implementation.
The v1 scientific suites and the W01/W02 investigations are read, not rewritten.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def subsets(xs):
    # Canonical order also makes nonminimal surviving sets reproducible across
    # interpreter hash seeds; the mathematical subset population is unchanged.
    xs = tuple(sorted(xs))
    for n in range(len(xs) + 1):
        yield from (frozenset(s) for s in itertools.combinations(xs, n))


def minimal(sets):
    ss = set(sets)
    return sorted((s for s in ss if not any(t < s for t in ss)), key=lambda s: (len(s), sorted(s)))


def serial_sets(ss):
    return [sorted(s) for s in ss]


def module_conflicts():
    vals = [dict(zip("abc", x)) for x in itertools.product([False, True], repeat=3)]
    axioms = {
        "k1": lambda v: v["a"],
        "k2": lambda v: not v["a"] or v["b"],
        "k3": lambda v: v["c"],
        "k4": lambda v: not v["c"] or v["b"],
    }
    K, M = frozenset(axioms), frozenset(["k1", "k2"])

    def models(k, observed=False):
        return [v for v in vals if all(axioms[a](v) for a in k) and (not observed or not v["b"])]

    def conflicts(k):
        return minimal(s for s in subsets(k) if not models(s, True))

    def repairs(k):
        return minimal(d for d in subsets(k) if models(k - d, True))

    fc, mc, fd, md = conflicts(K), conflicts(M), repairs(K), repairs(M)
    all_full_repairs = [d for d in subsets(K) if models(K - d, True)]
    partial_survivors = [d for d in subsets(K) if all(d & c for c in mc)]
    invalid_survivors = [d for d in partial_survivors if not models(K - d, True)]
    # This elementary frequency score is an explicitly cheap, nonprobabilistic
    # comparator. It does not implement the source's unreceived estimator.
    freq = lambda cs: {a: sum(a in c for c in cs) for a in sorted(K)}
    # Two stipulated distributions show that query answers alone do not fix
    # probabilistic mass. These are not empirical or source-estimator outputs.
    full_weights = {tuple(sorted(d)): w for d, w in zip(fd, [.02, .03, .60, .35])}
    module_weights = {("k1",): .9, ("k2",): .1}
    full_marginals = {a: round(sum(w for d, w in full_weights.items() if a in d), 12) for a in sorted(K)}
    module_marginals = {a: round(sum(w for d, w in module_weights.items() if a in d), 12) for a in sorted(M)}
    assert [sorted({v["b"] for v in models(t)}) for t in (K, M)] == [[True], [True]]
    assert set(mc) <= set(fc)
    assert all(d in partial_survivors for d in all_full_repairs)
    assert all(not models(K - d, True) for d in md)
    assert len(fd) == 4 and len(md) == 2
    return {
        "case_id": "CASE-REL-V2-01",
        "component_map": {"k1": "a", "k2": "a implies b", "k3": "c", "k4": "c implies b"},
        "same_background": [], "observation": "not b", "full_theory": sorted(K), "module": sorted(M),
        "before_observation_projected_models_on_b": {"full": [True], "module": [True]},
        "full_minimal_conflicts": serial_sets(fc), "module_minimal_conflicts": serial_sets(mc),
        "full_minimal_repairs": serial_sets(fd), "module_minimal_repairs": serial_sets(md),
        "all_module_minimal_repairs_fail_full_problem": True,
        "partial_conflict_operation": {
            "operand": serial_sets(mc),
            "receiver_constraint": "For every returned conflict C, require at least one removed component in C.",
            "unfiltered_removal_sets": 16, "surviving_removal_sets": len(partial_survivors),
            "all_full_consistency_repairs_retained": True,
            "surviving_nonrepairs": serial_sets(invalid_survivors),
            "soundness_reason": "If Delta misses C, the remaining full theory contains the same inconsistent C under the same background and observation.",
        },
        "cheap_frequency_control": {"module_conflicts": freq(mc), "full_conflicts": freq(fc), "meaning": "number of received conflicts containing the component; not a posterior"},
        "ranking_nonentailment": {
            "stipulated_full_weights": [{"diagnosis": list(d), "weight": w} for d, w in full_weights.items()],
            "stipulated_module_weights": [{"diagnosis": list(d), "weight": w} for d, w in module_weights.items()],
            "full_component_marginals": full_marginals, "module_component_marginals": module_marginals,
            "k1_vs_k2_order_reversed": full_marginals["k1"] < full_marginals["k2"] and module_marginals["k1"] > module_marginals["k2"],
            "ceiling": "Query preservation places no restriction on these weights. A probability-preserving projection would prohibit choosing incompatible weights this way and must be supplied separately.",
        },
        "source_boundary": "This does not claim the selected M was produced by Bonatti's extractor, or that the published component estimator accepts this incomplete family.",
    }


def canonical_view(view):
    return {
        "attributes": sorted(view["attributes"], key=lambda a: a["id"]),
        "rows": sorted(view["rows"], key=lambda row: row["id"]),
    }


def version(view):
    return hashlib.sha256(json.dumps(canonical_view(view), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def context_lens():
    f = json.loads((HERE / "fixture.json").read_text())
    attrs = [{"id": a, "meaning": f["attribute_meanings"][a]} for a in f["attributes"]]
    rows = [{"id": o["id"], "cells": {a: a in o["attributes"] for a in f["attributes"]}, "evidence": "stipulated finite incidence"} for o in f["objects"]]
    v1 = {"attributes": attrs, "rows": rows}
    added = f["update"]["object"]
    v2 = copy.deepcopy(v1)
    v2["rows"].append({"id": added["id"], "cells": {a: a in added["attributes"] for a in f["attributes"]}, "evidence": "stipulated new actual row"})
    vu = copy.deepcopy(v2)
    vu["rows"][-1]["cells"]["d"] = None
    c = {"view": copy.deepcopy(v1), "complement": {"note": "retain case annotation", "presentation_order": [r["id"] for r in rows]}}
    get = lambda state: copy.deepcopy(state["view"])

    def put(view, state):
        return {"view": copy.deepcopy(view), "complement": copy.deepcopy(state["complement"])}

    laws = {
        "GetPut": put(get(c), c) == c,
        "PutGet": get(put(v2, c)) == v2,
        "PutPut": put(vu, put(v2, c)) == put(vu, c),
    }
    assert all(laws.values())

    def valid(view, premise, conclusion):
        contrad = []
        unresolved = []
        for row in view["rows"]:
            cells = row["cells"]
            if all(cells[a] is True for a in premise):
                if any(cells[a] is False for a in conclusion):
                    contrad.append(row["id"])
                elif any(cells[a] is None for a in conclusion):
                    unresolved.append(row["id"])
            elif not any(cells[a] is False for a in premise):
                if not all(cells[a] is True for a in conclusion):
                    unresolved.append(row["id"])
        return {"status": "false" if contrad else "unknown" if unresolved else "true_in_declared_context", "counterexamples": contrad, "unresolved_rows": unresolved}

    note_changed = copy.deepcopy(c)
    note_changed["complement"]["note"] = "new note only"
    reversed_rows = copy.deepcopy(v1)
    reversed_rows["rows"].reverse()
    # The semantic hash includes meanings and evidence labels; it is not an
    # incrementing history counter, and no chronology is inferred from it.
    assert version(v1) == version(get(note_changed)) == version(reversed_rows)
    assert version(v1) != version(v2) != version(vu)
    return {
        "case_id": "CASE-REL-V2-02", "source_type": "C = V x N", "view_type": "stable object/attribute IDs, attribute meanings, three-valued incidence, evidence labels",
        "get": "get(V,N)=V", "put": "put(Vnew,(Vold,N))=(Vnew,N)",
        "laws_checked": laws,
        "semantic_versions": {"K1": version(v1), "K2_actual_negative_d": version(v2), "K2_unknown_d": version(vu)},
        "actual_delta": {"kind": "add_row", "object_id": added["id"], "cells": v2["rows"][-1]["cells"]},
        "abc_implies_d": {"before": valid(v1, "abc", "d"), "after_actual_row": valid(v2, "abc", "d"), "unknown_instead_of_negative": valid(vu, "abc", "d")},
        "a_implies_b_after": valid(v2, "a", "b"), "b_implies_a_after": valid(v2, "b", "a"),
        "note_only_edit_preserves_semantic_version": True, "row_reorder_preserves_semantic_version": True,
        "cheap_direct_assignment_equals_lens_put_view": get(put(v2, c)) == v2,
        "counterexample_boundary": "A known-positive antecedent and known-negative consequent refute the implication; unknown d does not.",
        "law_boundary": "These equations establish this product lens. They establish neither the truth of cells nor a law for an arbitrary history-incrementing synchronization algorithm.",
    }


def graph_fork():
    # Four typed persistent nodes and an irrelevant Aux node distinguish the
    # complete host graphs from their overlap subgraphs.
    nodes = {"m": "Method", "x": "ClassX", "y": "ClassY", "z": "ClassZ", "w": "Aux"}
    hosts = {h: {"nodes": nodes, "edges": [["m", "host", h]]} for h in "xyz"}
    overlap = {"nodes": {n: t for n, t in nodes.items() if n != "w"}, "edges": [["m", "host", "x"]]}
    alpha = lambda h: {"HostX": h == "x", "HostY": h == "y", "HostZ": h == "z"}

    def successors(h):
        return ["y", "z"] if h == "x" else []

    def reachable(h):
        todo, seen = [h], set()
        while todo:
            t = todo.pop()
            if t in seen:
                continue
            seen.add(t)
            todo += successors(t)
        return seen

    def embeds(a, b):
        # Typed names force the map in this exact example; this is not a general
        # graph-isomorphism or critical-pair procedure.
        return all(b["nodes"].get(n) == t for n, t in a["nodes"].items()) and all(e in b["edges"] for e in a["edges"])

    rows = {"G" + h.upper(): [a for a, yes in alpha(h).items() if yes] for h in "xyz"}
    selected = ["G" + h.upper() for h in "xyz" if alpha(h)["HostX"]]
    relevant = any(embeds(overlap, hosts[h]) for h in "x")
    assert overlap not in list(hosts.values()) and relevant
    assert not reachable("y") & reachable("z")
    completions = ["x", "y"]
    fork_bools = [len(successors(h)) > 1 for h in completions]
    return {
        "case_id": "CASE-REL-V2-03", "graph_profile": "finite typed directed multigraphs, injective matches, node-preserving DPO host-edge replacement",
        "complete_hosts": hosts, "predicate_dictionary": {"HostX": "host(m,x) exists", "HostY": "host(m,y) exists", "HostZ": "host(m,z) exists"},
        "context_rows": rows,
        "rules": {
            "rY": {"L_nodes": ["m", "x", "y", "z"], "L_edges": [["m", "host", "x"]], "K_edges": [], "R_edges": [["m", "host", "y"]]},
            "rZ": {"L_nodes": ["m", "x", "y", "z"], "L_edges": [["m", "host", "x"]], "K_edges": [], "R_edges": [["m", "host", "z"]]},
        },
        "intent_to_host_guard": {"intent": ["HostX"], "guard": "host(m,x) exists", "finite_admitted_domain": selected, "actual_applicable_rules": ["rY", "rZ"]},
        "overlap": overlap,
        "subgraph_relevance_control": {"overlap_is_literal_complete_context_row": False, "overlap_embeds_in_admitted_GX": relevant, "overlap_embeds_in_GY": embeds(overlap, hosts["y"]), "consequence": "Complete-row membership would discard a relevant overlap; retain a subgraph-closure/embedding obligation."},
        "fork": {"source": "GX", "left": "GY", "right": "GZ", "left_reachable": sorted(reachable("y")), "right_reachable": sorted(reachable("z")), "common_reducts": [], "reason": "Both targets are irreducible and their host endpoints have different node types."},
        "selected_domain_closed": False,
        "partial_input": {"HostX": None, "HostY": None, "HostZ": False, "background": "exactly one host among x,y,z", "admitted_completions": ["GX", "GY"], "fork_possible": any(fork_bools), "fork_necessary": all(fork_bools)},
        "scope": "The input genuinely lacks host evidence. If its host is already available, use it and remove incompatible completions. This is an exact two-rule construction, not a general critical-pair implementation or a theorem that FCA computes confluence.",
        "reverse": "The rewrite fork can be projected to modeled rows by this dictionary. Its existence alone neither resolves an unknown actual host nor supplies an expert's universal FCA answer.",
    }


def alignment_limit():
    # A learned diagnostic bit and every cached diagnostic answer remain the
    # same under two possible *ontology meanings*. The bit cannot determine
    # which meaning was intended.
    observations = [0, 1, 2, 3]
    diagnostic_symbol = {x: int(x >= 2) for x in observations}
    interpretations = {
        "I1": {"Low": [0, 1], "High": [2, 3]},
        "I2": {"Low": [2, 3], "High": [0, 1]},
    }
    alignments = {k: {str(z): next(name for name, xs in terms.items() if set(xs) == {x for x in observations if diagnostic_symbol[x] == z}) for z in [0, 1]} for k, terms in interpretations.items()}
    assert alignments["I1"] != alignments["I2"]
    return {
        "case_id": "CASE-REL-V2-04", "observation_universe": observations,
        "supplied_diagnostic_mapping": diagnostic_symbol,
        "two_compatible_ontology_interpretations": interpretations,
        "different_required_alignment_maps": alignments,
        "nonidentifiability": "Diagnostic symbols and cache answers are identical in the two interpretations, while correct ontology correspondences differ.",
        "actual_reverse_construction": {"extra_received_input": "An explicit vocabulary interpretation I1 and dictionary {0:Low,1:High}", "operation": "Rename already interpreted symbols, retain the interpretation/version in the diagnostic context, and test whether the diagnostic answer factors through this renaming.", "ceiling": "This is a hand-supplied alignment adapter; it is not produced by learning, caching, or an unnamed ontology matcher."},
        "exclusion": "No statement about the accuracy, internal features, or actual cache key of Discret2DiMO or Discret2DiMO-DC follows.",
    }


def main():
    result = {"schema": "IMKE.W03.original-discriminators.v1", "author_role": "A2 continuation coauthor, not independent D reviewer", "module": module_conflicts(), "context_lens": context_lens(), "fca_graph": graph_fork(), "alignment": alignment_limit()}
    (HERE / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"cases": [v["case_id"] for v in result.values() if isinstance(v, dict) and "case_id" in v], "module_partial_candidates": result["module"]["partial_conflict_operation"]["surviving_removal_sets"], "lens_laws": result["context_lens"]["laws_checked"], "literal_membership_counterexample": result["fca_graph"]["subgraph_relevance_control"]}, indent=2))


if __name__ == "__main__":
    main()
