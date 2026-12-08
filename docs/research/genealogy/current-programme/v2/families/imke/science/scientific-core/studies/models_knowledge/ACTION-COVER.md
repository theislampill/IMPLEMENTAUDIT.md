# Action-support representation design across A2 and A3

**S author-support construction.** This is new integrative reasoning and finite construction for S, not a new qualification of either parent and not an independent S judgment. The initial lead was also raised independently in the root author's branch map; shared antecedents and subsequent discussion make it one coauthored reasoning path, not independent corroboration.

## 1. The scientific change

A2's exact question factorization and A3's common optimal-action criterion do different work. The first preserves an answer; the second can permit a useful decision after some answers are lost. A2 additionally supplies exact formal legality menus. Their composition makes it possible to **design a task-sufficient representation from available actions and constraints**, instead of selecting an abstraction first and hoping that a later receiver can use it.

This is useful even with no worldwide novelty. It gives a constructive route, a counterexample to a unique “least information” representation, and a concrete reason why changing a task or receiver can invalidate a previously sufficient summary. The route does not need an ontology runtime, a new graph platform or a general learning algorithm. A finite action table is sufficient for the constructed cases.

## 2. Types, criterion and quantifiers

Let H be a finite nonempty set of modeled states and A a finite set of **ground action identities**. For each h, let F(h)⊆A be the complete formal legal menu. Supply independently a task loss L(h,a), or an explicitly interpreted acceptance test. In the usual constrained optimization task define

O_F(h) = argmin{L(h,a) : a∈F(h)}.

If F(h) is empty, O_F(h) is empty; if a necessary loss/menu is missing, the result is UNKNOWN rather than empty. A receiver may have a separately declared executable-operation set R(h). For a mathematical recommendation, no external effect authority is required. A claim of actual intervention must additionally receive the relevant correspondence and authorization, rather than treating formal legality as permission.

For a declared task, let C(h) be the resulting acceptable set, for example O_F(h)∩R(h), or {a∈F(h)∩R(h):L(h,a)≤τ}. Threshold acceptability, legal optimality and unconstrained optimality are different questions. They are not interchanged below.

For a representation r:H→Z, the criterion is:

∀z∈r(H), ∃a_z∈A, ∀h∈r⁻¹(z): a_z∈C(h).

The action is chosen from the representation class, before the actual h is otherwise known. This is not ∀h∃a. It requires a nonempty common acceptable set for every used representation fiber. Empty H is not a success case. A known-empty set, incomplete menu, unknown actual state and missing receiver capability have separate meanings.

The decoder d:Z→A chooses a common action in each fiber. This is a one-decision sufficiency criterion. It supplies no claim about repeated transitions, a learned abstract MDP, optimality over trajectories, or the cognitive ability of a human/LLM to decode the representation.

### Exact-answer contrast

If the task is to recover one total answer q:H→Y, the coarsest sufficient partition is the equality partition of q. Every sufficient partition refines it. This inherited factorization result belongs to A2 CMP-01 and its shared A1 ancestry. If the task instead accepts several different actions in a state, the permissible merge relation need not be transitive and a unique coarsest sufficient partition need not exist.

## 3. Constructive discriminator: no unique coarsest partition

A3’s terminal adversarial evidence already contains the following three-state/three-action pattern (states u/v/w, renamed s1/s2/s3 here). It is inherited scientific evidence, not a new S witness. S extends its analysis to all partitions, incomparable maximal coarsenings and the support-cover construction:

| State | Acceptable actions |
|---|---|
| s1 | a, b |
| s2 | b, c |
| s3 | a, c |

Each pair has a common acceptable action: b for s1/s2, c for s2/s3, and a for s1/s3. The three-way intersection is empty. The five set partitions of H contain exactly four feasible ones: the discrete partition, and each of the three two-cell partitions. All three two-cell partitions are maximal coarsenings; none is coarser than the other two. Their only common coarsening is the infeasible one-cell partition.

Therefore there is no greatest, or uniquely coarsest, action-sufficient partition under refinement. This is stronger than observing that two algorithms produce different outputs: the criterion itself permits several incomparable answers. Choosing a fixed tie-breaking optimal policy would produce one answer partition, but would add a policy-selection premise and conceal admissible alternatives. The construction does not dispute uniqueness of an exact q-kernel or a source theorem stated under stronger assumptions.

If the protected exact answer is q(s1)=10, q(s2)=20, q(s3)=30, exact answer preservation needs three labels. The same supplied state information allows an action-sufficient representation with two labels. This is a change of criterion, openly declared; it is not a demonstrated compression or usability gain for an unchanged exact-answer task.

A pairwise graph whose edges mean “these two states can share an action” is complete here. Its complete three-vertex clique is nonetheless not jointly encodable by one action. A representation designer must preserve the full action-support sets or an equivalent higher-order constraint; pairwise compatibility alone is insufficient.

## 4. Minimum-label construction as a finite cover

For every a∈A define its support E_a={h∈H:a∈C(h)}. Assume the encoder knows the true h, all C(h) are complete, and no restriction other than these supports constrains encoding. Let k_rep be the least number of nonempty representation classes that admit a deterministic acceptable decoder. Let k_cover be the least number of action supports whose union covers H.

**Claim:** k_rep = k_cover when a cover exists; if some state has no acceptable action, neither task is feasible.

**First inequality.** From any feasible representation, choose its decoded action for each class. That action's support contains the entire class. The supports of the chosen actions therefore cover H. Duplicate decoded actions may be discarded, so k_cover≤k_rep.

**Second inequality.** From a cover by k action supports, assign each h to one covering action and encode the assigned action's label. Every nonempty label class lies within its decoded action's support, so the representation is sufficient and has at most k labels. Thus k_rep≤k_cover.

If some complete C(h) is empty, no representation can admit an acceptable decoder and no action-support family covers H; assign both minima +∞. This infeasible case is distinct from a missing menu, for which the acceptable relation and therefore the optimum remain unknown. The proof constructs a representation and decoder from a cover; it does not establish that finding the best cover is cheap. The shipped script uses exhaustive subset search as a deliberately small comparator. It evaluates all 343 nonempty action-menu tables on three fixed states and three actions and checks the equality against exhaustive partition enumeration. That finite sweep is an implementation discriminator alongside the written proof, not a theorem inferred from sample success.

For the triangle there are three minimum two-action codebooks: {a,b}, {a,c}, {b,c}. A full three-row table is an equally adequate account. The cover tells the designer which choices are possible; an actual resource objective must choose among them. Label count does not measure bits, prompt tokens, search time, explanation burden, acquisition cost or maintenance cost. With nonuniform label or action costs, the optimization objective changes. With safety, fairness or other non-scalar constraints, it may be preferable to preserve a feasible set rather than scalarize it.

## 5. A crucial nontrigger: an encoder cannot use an unobserved state

Suppose the actual encoder receives only an observation o(h), which has the same value at s1, s2 and s3. It cannot implement the favorable two-cell partition by silently inspecting h. Any realizable encoding factors as r=f∘o, hence the observed class retains all three states and its common acceptable set is empty.

The correct construction first derives the encoder's actual information classes B_z=o⁻¹(z) and forms C_o(z)=∩_{h∈B_z} C(h). A deterministic zero-error receiver exists only where every reachable C_o(z) is nonempty. If so, minimum-label compression may be solved over the **observation classes**, using the common-action supports on those classes. If some C_o(z) is empty, relabeling or formatting cannot cure the information deficit. A new observation, a changed action class, an acceptable loss relaxation, or a different decision objective would be needed and must be declared.

This guards against a particularly misleading result: an author who has the full case table can design a partition that a cold operational receiver cannot select. A2's FCA scale is a mapping over modeled rows, not an observation of the actual row. A3's conditional knowledge can explain the map without supplying the missing sensor or state.

## 6. Actual A2 output enters an A3 constraint

The copied A2 operands are `experiments/fca_actions/inputs.json#/existing_action_outputs/repair_domain_common` and `/repair_selected_action_receiving`. They bind the genuine repair carrier {XX,XY}, preserve the ground move `moveMethod(a,X,Y)`, and supply its two modeled transitions. Its score deltas are +1 at XX and −3 at XY. It is the only common formal legal action on this population.

Introduce an S receiving question: “Does the returned common action satisfy a design requirement of nonincreasing score in every compatible state?” This is an additional task requirement, not a correction to A2's original soft-objective repair semantics. The supplied +1 row rejects that common action. Because the inherited legal intersection contains no other action, no common legal action can meet the new nonincrease criterion.

This is a legitimate partial receiving operation. It does not require score deltas for every noncommon action, since no such action can satisfy the common-legality condition. It does not prove that each state lacks an individually improving action, that a multi-step plan fails, or that the A2 repair is unfit for its original task. A2's admitted detour remains valid; the new design objective can intentionally exclude it. The example supplies an actual cross-lineage contradiction witness instead of turning “legal differs from useful” into an unsupported slogan.

The reverse A3→A2 contribution is precise: the design question supplies the extra acceptance predicate on the **same** state/action carrier and changes the query from CommonLegal(H) to CommonLegalAndNonworsening(H). It does not change A2's source transition table or establish that this stricter query is always preferable. The operation can be performed with a two-row table.

### Legality before optimization

A separate changed-premise case has loss-minimizing a in both states, but legal menus {b} and {c}. The intersection of legal actions with the unconstrained argmin is empty in each state; constrained optimization instead yields b and c. Both calculations are correct for their respective specifications. “First find the global optimum, then drop illegal actions” is not generally a way to solve legal optimization. The resulting cross-lineage interface must say which task is intended before applying an action-support construction.

## 7. Receiver limits and changed premises

Restricting the triangle receiver to operation a makes s2 infeasible. This is a stipulated capability ablation, not an observation about any real human or model. A text description of b cannot substitute for the ability to perform b when the criterion requires execution; conversely, a purely explanatory task should not inherit that execution prerequisite.

If a new state s4 accepts only c, the old codebook {a,b} is no longer sufficient. The revised problem still has two-action covers, such as {a,c}; failure of one old codebook is not proof that richer representation is universally necessary. The codebook, its source-state support and its task/receiver assumptions give a selective reopening route. Historical validity on the original three-state carrier survives. A changed loss, new state, altered legal menu or changed receiver operation set can each require different rechecking.

## 8. Novelty, ancestry and competing explanations

The inherited foundations are A2 CMP-01's factorization, CMP-02's nonempty common-action intersection, CMP-04's common-witness requirement, and A3 C-P02's decision-sufficiency analysis. The current derivation composes these with constrained action selection, actual A2 transition outputs and representation choice. The triangle is inherited from `IMKE-D-Final-Qualification-Evidence-20261206.zip!qualification/a3-adversary/independent-discriminators.json#/joint_representation` (member SHA-256 `ad1d631af1b2a6a40882442f2e8f3ba75d514c83602b97d4929ffb1d70384af3`). The all-partition extension, cover proof, encoder restriction and received nonworsening calculation are S author derivations; they are not counted as new independent foundational discoveries.

Focused primary-source receiving inspected Li, Walsh and Littman's *Towards a Unified Theory of State Abstraction for MDPs* (2006), author-hosted PDF, especially §§3.2–3.4 and §3.6. Its policy-irrelevance criterion already retains a common optimal action in each abstract class and distinguishes representing an optimal policy from learning or planning correctly in an aggregated MDP. This is close prior art that defeats a broad new-foundation claim. Our one-decision cover does not claim its dynamic guarantees. URL: https://thomasjwalsh.net/pub/aima06Towards.pdf .

The PMLR primary abstract of Abel et al., *Value Preserving State-Action Abstractions* (2020), identifies state/option composition with near-optimal behavior guarantees under assumptions. Only the abstract/metadata was received, so it is a boundary and recovery route, not an independently inspected theorem used by this proof. URL: https://proceedings.mlr.press/v108/abel20a.html .

The covering connection also has direct primary antecedents in source coding. Tuncel, Koulgi, Regunathan and Rose, *Zero-error Source Coding with Maximum Distortion Criterion* (DCC 2002), §§1–2, identify feasible scalar codebooks with covers by admissible reproduction neighborhoods and minimize their size. Their displayed graph setting takes equal source/reproduction alphabets and zero self-distortion; they note extensions but omit the extended proofs. Our explicit bipartite state/action support proof avoids importing those omitted general-case proofs. The correspondence is nevertheless close prior art, so describing this finite cover as a new information-theoretic foundation would be unjustified. Source: https://scl.ece.ucsb.edu/sites/default/files/publications/d02_1_0.pdf .

Basu, Seo and Varshney, *Hypergraph-based Source Codes for Function Computation Under Maximal Distortion* (arXiv:2204.02586v2, 28 December 2022), abstract and introduction, further receive the established functional-compression/hypergraph route. Their problem includes approximate function reconstruction and richer distributed or side-information regimes. This branch has not reconstructed their detailed coding theorems and imports none of their rates or optimality guarantees. Source: https://arxiv.org/html/2204.02586v2 .

The useful scoped composition is proposed as an S author result at the analytical scope stated here. A result new relative to the whole IMPLEMENTAUDIT inheritance is **not adjudicated by this contribution**; root must compare its actual received predecessor corpus. Wider scientific novelty is not claimed. The finite-cover equivalence is elementary and is not offered as a new optimization algorithm. It is a derivation developed in this S branch; no whole-programme absence claim is made. The parent has additionally received SPR ESI-RC-RT10 and EPLT-C0003 as earlier programme foundations for common decisions and consumer-relative representation.

The smallest scientific arity is two input lineages for the intended cross-lineage reading: A2 supplies modeled legal menus/representation criteria; A3 supplies task acceptance and receiver-sensitive decision use. Their mathematics can be written without any discipline names. A1 can supply a warranted observation/information class or preservation route, but the abstract cover result does not require all three lineages. Removing A2's legality still leaves A3's action sufficiency problem; removing A3's loss leaves the inherited common-legal-action problem. Removing the actual coupling prevents the *conjunctively constrained* receiver from being assessed, not every possible action method.

## 9. Burden, stopping and successor use

Construction requires complete state/action semantics or sound uncertainty handling, a loss/acceptance specification, receiver operation information, an encoder observation map, action-support calculation, codebook selection, decoder provision and maintenance after premise changes. Exhaustive partitions grow rapidly and are not proposed as production machinery. Direct inspection, retaining the complete small table, or retaining a short conditional rule remain adequate alternatives. No measured net benefit, human comprehension gain, autonomous learning or target deployment effect is reported.

The bounded question is resolved by the proof and finite discriminators. Further broad search cannot turn this into a priority claim without a substantially wider investigation, which is unnecessary for the current scoped claim. A concrete engineering proposal reopens actual state observability, complete legality/loss correspondence, decoding cost, uncommon-state coverage and maintenance burden. A sequential-policy claim additionally needs transition and continuation conditions; the present one-step result does not supply them.

Run `python action_cover.py`. It reads only adjacent `action-cover-inputs.json` and writes `action-cover-results.json`. The input retains the exact source hash and copied original operands. The finite suite includes the triangle, all five partitions, all minimum covers, all 343 nonempty three-state/three-action tables, actual A2 score receiving, legality order, receiver restriction, missing versus empty data, unknown encoder and changed-state codebook failure. The output is author evidence and must enter D's two independent S functions with the rest of the same frozen core.
