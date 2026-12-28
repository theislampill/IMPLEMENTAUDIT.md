# Sidecars

Use Graphify only for unfamiliar, majority-code, terrain-shaped work lacking a
one-search answer; otherwise search/read/Git. Graphify is orientation only.
Live files remain proof. Graphify absence does not block consumer runs.
IMPLEMENTAUDIT self-maintenance may use Graphify; no sidecar output enters the release package.
First run: detect optional tools only with a shipped detection route; TokenSave
remains explicit/on-demand. Document install or usage commands.
Install or configure tools only after explicit authorization.
Index/export/write sidecar outputs only after separate explicit authorization. No silent install.
No silent indexing. Storage is representation-specific: Graphify catalogues stay
outside the repo. TokenSave's separately authorised repo-local database is the
representation-specific exception; keep it untracked, non-packaged and
retention/cleanup-disclosed. ActiveGraph custody stays in the governed run root
or an authorised temporary path.

Note with every graph: tool and version, scan root (canonical repo-relative path),
include and exclude rules, the commit it was built at (`built_at_commit`),
`llm: false`, and the SHA-256 of the graph file. Use the smallest graph whose scope
holds the question. It is fresh only when all of this holds:

```bash
git diff --quiet <built_at_commit> -- <scope>            # exit 0: no tracked file changed
git status --short --ignored -- <scope>                  # empty: nothing added or ignored there
git rev-parse HEAD                                       # name it beside built_at_commit
```

Anything else, an unknown commit, a link in the scope or a changed graph file is
`stale-sidecar` and routes to ordinary search. Broaden once at most, to the
declared parent graph, and give the reason: miss, ambiguity or cross-scope. An
extractor/relation-model omission (`relation-omission`) is not cured by a larger
graph or a model: use a live census. Log scope, nodes, links and result of each
query as orientation only.

## Privacy and spend

Graphify 0.8.37 lacks `--code-only`; `--no-cluster` lost terrain. Reject
`llm: true`. Semantics need positive/no-LLM cells and owner-named backend;
auto-detection authorises nothing. Content may leave; a filename heuristic
filters it, and zero may mean unmeasurable spend.
Ollama is explicitly unauthorized: "owner said Codex, not Ollama".

A known miss: in our own repository both graph sizes overlooked a call through a
variable. An empty answer is no proof that nothing is there.

TokenSave is optional code navigation, not another terrain or custody authority.
Use it only when a supported code-relation question makes a repeated or
transitive source walk worthwhile. Only an operator/checker-controlled adapter
outside candidate authority can establish currentness; claim fields alone never
do. The checker executes that adapter against the live checkout using its fixed
supported sync/reconnect route, then compares the strict result with the claimed
checkout/database expectation. An absent, failed, timed-out, malformed or
mismatched execution is `TOKENSAVE_FRESHNESS_UNVERIFIED`, never
`TokenSave-derived`, and routes to live Gemba. Stale, wrong-worktree,
branch-unknown or unverifiable bindings also route to Gemba. Classify a result
only after that gate as `TokenSave-derived`, partial, stale, unsupported or
unresolved, then confirm consequential findings in live source. Database
freshness proves only the represented population: unsupported languages,
extraction failures, dynamic dispatch, generated code and external dependencies
remain outside it. Same-name/cross-language conflicts fall back to Gemba.

Documentation, policy, public projection, non-code artefacts, an exact supplied
file and tiny reversible work are `NO TOKENSAVE` cheap paths. Presence authorises
no install, indexing, config or ignore edit. Repo-local state may retain complete
function bodies and rendered-source cache; keep it untracked, disclose documented
metadata network calls, and clean it deliberately. Editing, test-running, session
and memory tools stay outside supported use. Impact is not edit authority;
affected tests are not acceptance; TokenSave plus Graphify is not independent
corroboration. Absence never blocks ordinary Gemba.

ActiveGraph: authorised `fork` / `diff` or non-authoritative mirror; run root
stays authoritative. Replay proves only supported recorded graph state; events,
forks, diffs, trials, promotion, snapshots and idle state establish only their
recorded state, lineage, structure, declared process boundary, graph update,
local integrity or quiescence. External effect, observation completeness,
semantic correctness, independence, owner authority, host security, engineering
closure and distributed correctness require independent evidence at that owner.
With no durable causal/counterfactual need, use no ActiveGraph.
Keep it in `custody.db` below the folder of the run or in an authorized temporary
place. Events added later are marked `historical_backfill`. A Capability Ledger
holds recorded gate passages only and is no claim of broad competence.

Never ship sidecar/run-root output, `custody.db`, graphs/caches/JSONL. No sidecar
output enters source, commits or the package.
