# Bounded author preparation criticism of root dependence receiving

**Role:** QF02 contributing S author; not an independent terminal reviewer. This criticism is limited to root developmental reconsideration §§3 and 6, root S-V2-R01 input/result/script, and QF03's supplied-policy expected-value scope. It does not assess all QF01 residual members, all nineteen QF03 reverse decisions, or overall S qualification.

## Scientific assessment at the inspected scope

The current S-V2-R01 calculation is sound under its declared premises. The inherited A3 DSR-W01 values are routine-fast error rate `1/100` and ambiguous-careful `1/50`. Root explicitly introduces a new binary-error interpretation for one task of each type. The three authored laws sum to one and preserve those marginals:

| Completion | P(11) | Expected count | P(any error) |
|---|---:|---:|---:|
| Nested | 1/100 | 3/100 | 1/50 |
| Independent | 1/5000 | 3/100 | 149/5000 |
| Exclusive | 0 | 3/100 | 3/100 |

For these two Bernoulli marginals, the nested and exclusive cases also attain the elementary possible-union bounds `[1/50,3/100]`. Thus the new `1/40` acceptance threshold lies inside the unresolved range. The source marginal-based expected count can be retained while the stronger risk question remains unresolved. Root does not attribute the two-task thresholds or joint laws to A3, does not count the completions as observations, and does not equate distinct task labels with independence.

A3's original routed expected-miss calculation `90(1/100)+10(1/50)=11/10` is linear expectation and needs no assumption of independent task errors. QF03's supplied-policy tables retain the same status: expectations and expected-error-rate constraints, not per-run safety guarantees. At 100 tasks routed cost `255` and expected misses `1.1` satisfy the stipulated constraints; at ten tasks careful `80,.029` is cheaper and has fewer expected misses than routing `84,.11`, while both satisfy the expected-rate constraint. No joint law is needed for those inherited comparisons. A change to an any-error or tail criterion would create an additional receiving need and may change the comparison.

Root §3 expressly does **not** rescue DSR-P05's rejected purpose/timing adapter, KM-P14 authority or C-P03 lifecycle costs. That boundary should remain. A separate W01-derived S event-model construction is legitimate; it is not evidence that the original generic field adapter was correct. The QF02 C-W06 branch replacement and other source-specific receivers remain separately identified.

Root §6 correctly distinguishes a retained relationship classification from a replaced source product, and preserves rejected-product history. It avoids making actual calibration, acquisition, setup or maintenance free. I received the QF02/QF03 coverage statements as summaries of the corresponding author dossiers; this criticism does not independently certify their whole populations or the numerical QF01 census.

## One preparation issue identified before freeze

At the inspected script version, `dependence_question.py` defines the two thresholds with hardcoded `F(3,100)` and `F(1,40)` rather than consuming `new_receiver_criteria` from `dependence-question-inputs.json`. The current file and constants agree, so no current reported scientific value is wrong. A future changed-criterion input would nevertheless be silently ignored, contradicting the stated re-entry mechanism.

Recommended bounded correction: read the thresholds from the input, report their values in the result, and make any fixed-case assertions explicitly checks of this exact input. Alternatively, assert the input thresholds equal the fixed declared constants. This is a preparation reproducibility correction, not a new scientific gate or a requirement for more experiments. Root was notified directly.

## Resource and evidence boundary

The criticism uses selected existing source fields and exact arithmetic. No A subject code, empirical study or whole qualification was rerun. It does not request a new experiment or wider novelty investigation. The construction is a useful conditional receiving discriminator explained by established probability. Final acceptance still belongs to the same two existing independent functions on the same final corrected subject.

Read routes: `root/DEVELOPMENTAL-RECONSIDERATION.md` §§3 and 6; `root/dependence-question-inputs.json`; `root/dependence-question-results.json`; `root/dependence_question.py`; `qf03/policy-inputs.json`; selected expected-value/feasibility and ceiling fields of `qf03/policy-results.json`; actual A3 DSR-W01/W05 case and analytical-output records already received in QF02.
