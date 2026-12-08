# Executed Information Retrieval discriminators

Run `python research/retrieval/probe_ir.py`. Inputs, outputs and code are delivered together. The source is Python3 standard library only. Run `python research/retrieval/validate_ir.py --self-test` for structural recovery checks and meaningful corrupted-copy controls.

## Observation

With complete stipulated labels, ranking B has AP0.8667 and A0.7000. Removing B's first two positive judgments reverses the observed order: A1.0 and B0.2. The implemented judged-only bpref also favors A in that biased pool. It does not restore the hidden positives. This is a counterexample to unconditional inference from an incomplete-label metric, not a claim that bpref lacks its documented robustness under appropriate sampling conditions.

With two documents read, the fixture's ideal topical ranking has linear-nDCG@2=1.0 but omits the disabling condition required by the task. A task-directed ranking has0.5912 and includes it. “Justified decision possible” is a deterministic requirement of this constructed task, not a measured human/model answer. A more appropriate relevance rubric could align nDCG with the task; the experiment shows why rubric meaning matters.

The same three-document BM25 corpus ranks the differently worded decisive passage second for `network lag`, third after supplied misleading blind expansion, and first after supplied explicit vocabulary. The two expansions have equal query length, but only one contains the decisive author-provided concepts. This is an information intervention, not a demonstrated autonomous discovery advantage. There is no claim that all relevance feedback drifts or that semantic methods are necessary.

A positive affine transform changes scores from0.1/0.2/0.7 to27/37/87 while preserving their order. A ranking observation alone does not identify probability calibration.

## Cost and fairness limits

The task-utility arms each read two documents; BM25 arms each score three documents. Corpus and scoring code remain fixed. The additional vocabulary and stipulated utility judgments are openly supplied information, not free learned expertise. Their elicitation cost is not timed. No operational latency, indexing economics, human attention, model competence or net benefit is estimated from this fixture.

## Validation scope

The validator checks explicit structural invariants and refuses copied data with a removed canonical claim, removed attribute, erased rejected-candidate mapping, missing UNKNOWN state, or promoted empirical probe label. These controls validate the recovery instrument at its stated scope. They do not independently review the research or establish that sources are correct.
