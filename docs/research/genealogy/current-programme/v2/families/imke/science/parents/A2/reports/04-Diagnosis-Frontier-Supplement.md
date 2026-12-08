# Bounded A2 author supplement: recent diagnosis mechanisms

**Date:** 6 December 2026. **Role:** contributing author, not reviewer or acceptance authority. This supplement investigates three specified papers and recommends how to retain their mechanisms in the existing diagnosis property population. It does not modify the original diagnosis lane. Exact access records and gaps are in `data/registry.json`; actual searches are in `research-history/diagnosis-supplement-search-log.json`.

## 1. Disposition

All three papers contribute material mechanisms that should be retained. Lack of full-text access limits the strength of the claim; it does not justify excluding the mechanism. Two papers remain at primary-abstract depth. For the third, the indexed publisher preview exposes additional introduction and method descriptions, including the actual cache hit/miss behavior. No full proof, source code, or experiment from these papers was independently replicated.

| Source | Retained mechanism | Existing canonical mappings | Evidence ceiling |
|---|---|---|---|
| SRC-DIA-S01 — IEEE, 2026, DOI 10.1109/TSMC.2025.3649682 | Approximate component posterior ranking directly from conflict information without explicitly enumerating diagnoses | DIA-P04; DIA-P08; contrast with DIA-P03 | Primary abstract and section outline; exact estimators and theorem assumptions unavailable |
| SRC-DIA-S02 — Frontiers of Computer Science, 2026, DOI 10.1007/s11704-025-50555-1 | Extract information from pseudo-normal observations using virtual key-node output flips; use iterative DFS to avoid recursive-call-stack failure | DIA-P09; DIA-P05; DIA-P08 | Primary abstract; key-node definition, pruning proof, and exact traversal unavailable |
| SRC-DIA-S03 — Neural Networks, 2025, DOI 10.1016/j.neunet.2025.107185 | Learn diagnostic representations from multiple simulated observations; reuse observation-to-diagnosis results through a dictionary cache | DIA-P01; DIA-P09; DIA-P08 | Primary publisher preview beyond abstract; complete algorithm and evaluation protocol unavailable |

These mappings are substantive extensions, not aliases that erase the new mechanisms. The recommended profiles below should be explicitly represented beneath the canonical properties. A new top-level property is not necessary if those dossiers can carry the separate bearers, inference contracts, and invalidation rules. If they cannot, split the dossiers rather than leaving only a generic “efficiency” sentence.

## 2. Direct component ranking from conflicts

### What the source supports

The IEEE paper, *Effective Fault Identification Approach for Model-Based Diagnosis*, is by Jihong Ouyang, Sen Huang, Jinjin Chi, Liming Zhang, and Xiangfu Zhao. It appeared online on 12 January 2026 and in volume 56(4), pp.2361–2373, April 2026. The primary abstract describes an incremental approximation of posterior component failure probabilities using hitting-set structure and conflict information, avoiding explicit diagnosis enumeration. It reports minimization theorems and closed-form parameterizations, but their statements were not accessible. The outline names an incremental BAMHS stage and a probability-based incremental hitting-set stage. Author identities and bibliographic fields were verified against publisher-deposited Crossref metadata. [SRC-DIA-S01]

### Scientific interpretation and recommended profile

Retain **PRO-DIA-S01: component-ranking output contract**. Its bearer is a conflict family, an assumed probabilistic model, an approximation procedure, and a requested component-level output. This changes the requested answer: a component ranking may be useful even when complete diagnosis enumeration is too costly. It is therefore a concrete alternative to an enumerate-all workflow, not a refutation of conflict/hitting-set duality.

The profile must distinguish a component marginal or score from a joint fault explanation. In a stipulated posterior supported only on `{a}` and `{b}`, both components may have positive probability while the joint event `{a,b}` has zero probability. Selecting several highly ranked components does not establish that they jointly form one explanation. This is an analytic discriminator constructed here, not an experiment from the paper.

The retained predicate is: **does this algorithm provide the specified component ranking, with the stated approximation and probabilistic assumptions, for the declared input conflicts?** Its current outcome is **UNKNOWN for exactness, calibration, and error bounds**, because the source abstract does not reveal the estimator, prior model, normalization population, conflict completeness requirement, or ranking-error guarantee. The existence of the proposed direct-ranking mechanism is supported.

Use it when a consumer needs an inspection order or a bounded component suspicion list. It is not an adequate substitute when the consumer requires all subset-minimal explanations, an exact joint posterior, or a guaranteed repair set. A frequency-of-conflict score or a bounded diagnosis sample is a cheaper comparison, but either requires its own semantic label and calibration. Do not rename a heuristic score “posterior probability” merely because it ranks components.

The paper's numerical accuracy and speed claims are not imported as validated effects. Their denominator, benchmark population, baseline configuration, uncertainty, and probability-calibration meaning were not inspected. The broader statement that every conventional diagnosis method must first enumerate all diagnoses would also be an overgeneralization; the existing diagnosis lane already distinguishes requested outputs and alternative algorithms.

## 3. Pseudo-normal evidence, virtual perturbation, and iterative traversal

### What the source supports

Tai, Ouyang, Li, Zhou, and Zhang propose DKIPNO for multiple pseudo-normal observations. The primary abstract describes virtually flipping outputs of key nodes and comparing those results with expected observations to identify more functionally normal components and reduce suspects. It separately introduces IterativeDFS to avoid recursive stack overflow, with evaluation on ISCAS’85 circuits. Springer records the version of record on 6 February 2026; the HEP page gives a 30 May 2025 online date. Those distinct metadata values are retained. The exact key-node definition and soundness conditions were not accessible. [SRC-DIA-S02]

### Scientific interpretation and recommended profiles

Retain **PRO-DIA-S02: pseudo-normal observation analysis** beneath DIA-P09 and DIA-P05. The bearer is a modeled component network, observed input/output behavior, and a virtual perturbation analysis. The mechanism matters because an output agreeing with the expected result does not by itself establish that every component is healthy: fault activation and masking can depend on input and internal relationships.

A virtual flip is a model calculation. It is not an additional physical observation, an intervention actually performed on the system, or an answer from an independent oracle. Its inferential force must come from the model and the procedure's assumptions. This is especially important when integrating the mechanism with DIA-P06: a counterfactual trace cannot silently be counted as a newly acquired measurement.

The output label “functionally normal under the examined observations” must remain distinct from “permanently healthy across every admissible input.” The exact scope of DKIPNO's component exclusion is unresolved at the present access depth. The predicate should therefore record the observation regime, selected key nodes, fault/activation model, exclusion certificate, and whether completeness of the remaining diagnosis population is proven. **Universal sound pruning is UNKNOWN**, not rejected and not established.

A direct structural dependency check or reasoning over additional real input/output cases is a cheaper comparison in a small circuit. The trigger for the richer profile is a meaningful population of agreement observations that still contain latent-fault information. It is not triggered by assuming that every normal output hides a fault.

Retain a separate **PRO-DIA-S03: traversal-resource profile** beneath DIA-P08. Its bearer is the algorithm's traversal representation and runtime, not the system's health state. Replacing recursive calls with an explicit iterative work structure can remove dependence on the language's recursion-stack limit. That does not establish bounded total memory, polynomial running time, diagnosis completeness, or absence of every possible resource failure. The missing exact worklist discipline, revisit policy, and completeness argument should remain named gaps. This resource mechanism must not be merged into the evidence-extraction mechanism merely because both occur in DKIPNO.

## 4. Learned multiple-observation representations and result reuse

### What the source supports

Tai, Ouyang, and Zhang's 2025 paper introduces Discret2DiMO and Discret2DiMO-DC. The publisher preview describes generating multiple observations with modified random seeds from simulated data, then changing the training setup to use those observations. It identifies a categorical variational-autoencoder predecessor and evaluates the proposed methods on a simulated three-tank model. The cache maps abnormal observations to diagnostic results: look up first, reuse a hit, and compute then store a miss. This is selected primary text beyond the abstract, although complete §4 algorithms and §5 experiments remained inaccessible. [SRC-DIA-S03]

### Scientific interpretation and recommended profiles

Retain **PRO-DIA-S04: learned diagnostic representation from multiple observations** beneath DIA-P01 and DIA-P09. Its bearer includes the simulator or data source, learned discretizer/representation, training distribution, generated model, and diagnostic inference. The input-to-symbol mapping is part of the diagnostic model. A failure can therefore arise from representation error as well as from the logical diagnosis stage. A richer set of training observations is a mechanism for changing the information available to learning; it is not a general proof that independently acquired evidence has increased.

Changing random seeds does not by itself establish statistical independence, coverage of the intended fault population, or transfer beyond the simulator. The validation predicate must name held-out generation conditions, fault and anomaly regimes, representation uncertainty, and the diagnosis outcome measured. None of those details is safely filled in from a headline accuracy percentage. A fixed expert discretization plus the same observations is a relevant comparator. So is the learned representation under an equal training and correction budget.

Retain **PRO-DIA-S05: context-valid diagnostic memoization** beneath DIA-P08, linked to DIA-P01. The abstract cache mechanism is supported. Its safe reuse contract is a further author inference: the cache key or invalidation policy must preserve every input that can change the returned diagnostic result. A repeated observation value under a different system model, discretizer, fault vocabulary, evidence window, or diagnostic policy may require a different answer. The accessible preview does not establish whether the paper's implementation includes these dimensions.

The predicate is **same cache key implies the same diagnostic result under the declared computation and context**. This can be tested or proved for a fixed deterministic profile; it remains UNKNOWN where key equivalence, hidden state, or version invalidation is unspecified. A cache hit must not be mistaken for fresh confirmation of a diagnosis. The cost profile includes lookup, storage, misses, key construction, invalidation, and repeated-observation frequency. Direct recomputation is a meaningful cheaper control when reuse is rare or memory is costly.

The reported improvements remain claims about the paper's simulated experiment. Relative percentage increases are not percentage-point changes or universal accuracy. No empirical superiority, train/test independence, leakage freedom, or cache soundness theorem is imported here.

## 5. Integration instructions and unresolved evidence

The supplement strengthens the frontier map in three ways. It adds an alternative **output target**, component ranking; an alternative **evidence-use mechanism**, analysis of pseudo-normal behavior; and an alternative **representation and reuse mechanism**, learned multiple-observation modeling with result caching. Each has a constructive role and a distinct failure mode. Existing canonical diagnosis properties can carry them if their profiles and observation maps are expanded explicitly.

Keep the candidate trajectories visible:

- “Exact posterior ranking without diagnosis enumeration” narrows to **a reported approximate direct-ranking method; exact error/calibration guarantees unresolved**.
- “Normal outputs certify healthy components” is rejected as a universal implication; **conditional pseudo-normal evidence extraction remains a supported proposed mechanism**.
- “Iterative traversal solves scalability” narrows to **a particular recursion-stack mitigation; broader resource and completeness guarantees unresolved**.
- “More simulated observations guarantee better diagnosis” narrows to **a representation-learning mechanism evaluated in one stated simulation context**.
- “Repeated observation permits unconditional cache reuse” narrows to **reuse conditional on diagnostic-context equivalence and invalidation**.

The three papers share institutional and author overlap, particularly the latter two, and remain bounded author claims rather than independent replications. A related 2025 low-cost-identification letter was discovered while tracing BAMHS; its bibliographic page was inspected only to flag prior related work, not to import its results into the IEEE paper. Do not count these as independent confirmations of identical claims or silently transfer a theorem between them.

Access stopping was justified by observed subscription/permission barriers and failed public retrievals, after exact-title, DOI, algorithm-name, author, and repository/code-route searches. No paywall or sign-in was bypassed. The sources remain in the conceptual population at their actual evidence ceilings. Further reading should resolve estimator assumptions, key-node pruning conditions, learned-representation coverage, and cache equivalence before any stronger theorem or implementation claim is made.

## 6. Metadata anomaly

The HEP page displayed generic correction/retraction boilerplate with empty DOI links; the same text appeared on an unrelated HEP article page. The Springer record inspected for the pseudo-normal paper did not present a corresponding notice. This is insufficient to assert that the paper is retracted or corrected. The anomaly is recorded as unresolved site-template metadata and is not used as substantive criticism of the scientific work. The two publisher dates also remain separately recorded.

## Sources

- **SRC-DIA-S01:** [Effective Fault Identification Approach for Model-Based Diagnosis](https://doi.org/10.1109/TSMC.2025.3649682). IEEE primary indexed abstract and outline; [Crossref publisher-deposited metadata](https://api.crossref.org/works/10.1109/TSMC.2025.3649682).
- **SRC-DIA-S02:** [Enhancing model-based diagnosis with multiple pseudo-normal observations by Key nodes and IterativeDFS](https://link.springer.com/article/10.1007/s11704-025-50555-1). Springer primary abstract, with [HEP record](https://journal.hep.com.cn/fcs/EN/10.1007/s11704-025-50555-1) cross-check.
- **SRC-DIA-S03:** [Two algorithms for improving model-based diagnosis using multiple observations and deep learning](https://www.sciencedirect.com/science/article/pii/S0893608025000644). Selected indexed primary publisher preview; [PubMed metadata/abstract](https://pubmed.ncbi.nlm.nih.gov/39862533/) corroborates publication identity.
