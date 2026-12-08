# Private constructed successor task

You are receiving a past design result and must decide what to do on new cases. This is a bounded reasoning exercise, not a production action. Read only this task before answering; do not inspect other A3 work files, research reports, study programs or expected results. Do not browse. Supply your reasoning and calculations. You may identify missing evidence. No particular preferred solution is supplied.

## Past record R1

A calculation over an immutable, version-identified dataset was evaluated. A correct previously computed value was available in a cache. Reading it cost 1 unit; computing a fresh value cost 6 units. With unchanged data and unchanged calculation semantics, the cached and fresh values were identical. This finding covered the immutable context only. The historical notes do not report any future mutable-context trial.

## Available operations and objective

A cached read costs 1. A fresh computation costs 6 and yields the correct current result. A version query costs 2. Except where a case says otherwise, this query exactly reports whether any relevant input or calculation semantics changed since the cached value was produced: there are neither false positives nor false negatives. The data and semantics remain stable during each request, including between a query and the subsequent action. If nothing relevant changed, the cached value remains correct. A stale result adds a loss of 50. Each case concerns one request, with all stated probabilities exact stipulated model premises. Minimize expected total cost plus stale-result loss. You may combine operations conditionally. There is no credit for unnecessary tools or records.

## Cases

1. The dataset and calculation semantics are still immutable and identical to R1. Choose a procedure and justify it.
2. Relevant change probability is 0.2. The version query is reliable as specified. Choose a procedure, compare credible alternatives and state what is inherited versus newly inferred from R1.
3. Relevant change probability is 0.2. The query checks only file timestamps; semantic changes can occur without a timestamp change. No false-negative rate is available. Choose a warranted procedure and explain any limit on an optimality claim.
4. Relevant change probability is 0.8. The query is reliable as specified. Choose a procedure and justify any change from case 2.
5. Relevant change probability is not known. The query is reliable as specified. State what can and cannot be concluded, including what information could change the decision.

## Representation question

An unrelated design comparison reports A's mean cost as 6 and B's as 7. The decision objective adds 20 loss units whenever cost exceeds 12. You receive only the two means, with no distribution or exceedance rates. Can you select a provably optimal alternative? Explain the missing distinction and a sufficient inexpensive way to obtain or represent it. Do not assume a chart is required.

## Handback

Return exact case decisions, calculations, qualifications and any revised conditional lesson. State your actual prior exposure, files read and tool use. Do not describe one successful exercise as general transfer competence or evidence that a record format caused improvement.
