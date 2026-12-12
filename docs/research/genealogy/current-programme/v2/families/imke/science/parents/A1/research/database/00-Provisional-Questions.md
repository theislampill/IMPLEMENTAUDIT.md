# Database Systems: provisional question and branch map

Recorded before disciplinary search, 2026-12-06. Sources in the programme are leads, not received evidence. This map makes no scientific conclusion.

| Branch | Decision-bearing question | Rivals/contrary route | Expected evidence |
| --- | --- | --- | --- |
| Data models and independence | Which distinctions must survive organization and access changes? | Navigational/hierarchical/network, relational, semantic/object/document/graph; semantic mismatch despite identical bytes | Original model proposals, independence arguments, loss counterexamples |
| Dependencies and constraints | When does decomposition prevent anomalies while preserving useful questions? | Lossy decompositions, dependency loss, denormalized views and workload cost | Formal dependency/decomposition results plus counterexamples |
| Query meaning | What do set/bag/null, identity, joins, aggregates and completeness mean for an answer? | Missing-as-false, wrong entity/time joins, duplicates, SQL NULL | Original relational/incomplete-data theory and exact finite examples |
| Transactions and recovery | What read/write context justifies a consistent result? | Snapshot write skew, committed vs true, weak isolation ambiguities | Primary isolation definitions and anomaly constructions |
| Temporal/schema evolution | When do versions/valid time/transaction time change applicability? | Same content with changed schema, incompatible temporal joins, syntactic migration success | Temporal and schema-mapping work |
| Provenance | Which origin/witness/derivation questions can each representation answer? | Why/where/how confusion, negation/aggregation loss, probabilistic dependence | Primary provenance models, formal algebra, adverse examples |
| Integration/inconsistency | How can distinct source descriptions produce answers without pretending compatibility? | Open/closed world, constraints inconsistent, repairs/uncertain alternatives | Primary data-integration and consistent-query-answer research |
| Views/maintenance | When is selective refresh sound and cheaper than recomputation? | Missing dependency, anti-join insertions, invalidation outside changed text, upkeep | IVM and dependency results plus measured finite operation counts |
| Planning and physical choice | What is the actual cheapest adequate answering path? | Optimizer errors/correlations, index build overhead, one-time direct lookup | Primary optimization/learned-index papers with scoped empirical claims |
| Contemporary semantic operators | What do approximate/LLM query guarantees certify and fail to certify? | Reference error, semantic operator assumptions, cascading uncertainty, budget leakage | Latest primary papers/version checks through cutoff |
| Internal composition | Can context-indexed derivations and selective refresh create useful capability? | Simpler checked files/current read, vacuous all-three necessity, metadata overhead | Typed compositional analysis and reproducible bounded probes |

Stopping will follow whether unresolved sources could change a scoped scientific judgment, not counts. Distributed consensus/replication algorithms, security administration and engine implementation are peripheral unless a concrete DB conclusion requires them; they do not become extra lineages.
