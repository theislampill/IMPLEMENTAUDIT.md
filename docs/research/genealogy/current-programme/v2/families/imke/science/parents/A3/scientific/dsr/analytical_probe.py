# SCIENTIFIC READING VIEW — prepared 7 December 2026.
# Restore the complete logical tree before executing this instrument.
# The body differs only by the declared extra final LF bytes; no instrument was run.
# Exact bytes: analytical_probe.py.gz; descriptor: analytical_probe.py.storage.json
# Restoration guide: ../../../../SCIENTIFIC_DATA.md
# SCIENTIFIC_BODY_BEGIN_3de667e5642c20b2
#!/usr/bin/env python3
"""Constructed finite DSR witnesses. No participants, tool trials or field data.
Every number is stipulated. Computation checks consequences, not real-world fit.
Run: python3 analytical_probe.py [output-json]
"""
import json
import platform
import sys
from pathlib import Path

def run():
    n = 100
    routine, ambiguous = 90, 10
    fast_time, careful_time, routing_time, setup = 1.0, 8.0, 0.2, 65.0
    fast_errors = {"routine":0.01,"ambiguous":0.40}
    careful_errors = {"routine":0.001,"ambiguous":0.02}
    def result(name,time,misses):
        return {"name":name,"total_time_units":time,
                "expected_misses":misses,
                "meets_time_le_300":time<=300,
                "meets_misses_le_2":misses<=2,
                "feasible":time<=300 and misses<=2}
    fast = result("uniform_fast", n*fast_time,
                  routine*fast_errors["routine"]+ambiguous*fast_errors["ambiguous"])
    careful = result("uniform_careful", n*careful_time,
                     routine*careful_errors["routine"]+ambiguous*careful_errors["ambiguous"])
    routed = result("typed_routing",routine*fast_time+ambiguous*careful_time+n*routing_time+setup,
                    routine*fast_errors["routine"]+ambiguous*careful_errors["ambiguous"])
    blind_mixtures=[]
    for careful_count in range(n+1):
        share=careful_count/n
        blind_mixtures.append(result(
            "type_blind_careful_count_"+str(careful_count),
            n*fast_time+(careful_time-fast_time)*careful_count,
            fast["expected_misses"]*(1-share)+careful["expected_misses"]*share))
    feasible_blind=[x for x in blind_mixtures if x["feasible"]]
    maximum_false_negative_rate=(2-routed["expected_misses"])/(ambiguous*(0.40-0.02))
    small_n=10
    small_routed=small_n*(0.9*fast_time+0.1*careful_time+routing_time)+setup
    small_careful=small_n*careful_time
    threshold=setup/(careful_time-(0.9*fast_time+0.1*careful_time+routing_time))
    surrogate={"baseline_dispatch":10.0,"candidate_dispatch":7.0,
               "baseline_error_rate":0.01,"candidate_error_rate":0.08,
               "correction_cost":100.0}
    surrogate["baseline_total"]=surrogate["baseline_dispatch"]+surrogate["baseline_error_rate"]*surrogate["correction_cost"]
    surrogate["candidate_total"]=surrogate["candidate_dispatch"]+surrogate["candidate_error_rate"]*surrogate["correction_cost"]
    causal=[]
    for software,training,observed in [(0,0,10),(1,1,6)]:
        causal.append({"software":software,"training":training,"observed":observed,
                       "model_software":10-4*software,"model_training":10-4*training})
    return {
        "metadata":{"evidence_kind":"EXECUTED_DETERMINISTIC_ANALYTICAL_MODEL",
                    "not":"No empirical trial, no human usability study, no autonomous competence test.",
                    "python_version":platform.python_version(),
                    "assumptions_are_inputs":True},
        "W01_routing":{"premises":{"task_count":n,"routine":routine,"ambiguous":ambiguous,
                      "time_units":"arbitrary comparable processing-resource units",
                      "error_rates":"stipulated expected errors, not measured probabilities",
                      "classification":"perfect type recognition in primary witness; labels available to all policies, but uniform/type-blind policies do not use them",
                      "setup_cost":setup,"per_item_routing_cost":routing_time,
                      "constraints":{"maximum_total_time":300,"maximum_expected_misses":2}},
                      "policies":[fast,careful,routed],
                      "type_blind_mixture_count":len(blind_mixtures),
                      "feasible_type_blind_mixtures":feasible_blind,
                      "max_ambiguous_false_negative_rate_for_error_constraint":maximum_false_negative_rate,
                      "conclusion":"Typed composition is feasible in this model; both uniform policies and enumerated type-blind expected mixtures are infeasible."},
        "W02_surrogate":surrogate,
        "W03_underdetermination":{"observations":causal,
                   "unobserved_discriminator":{"software":1,"training":0,"model_software":6,"model_training":10},
                   "conclusion":"Both models fit all stipulated observations; the software-only effect is not identified."},
        "W05_cost_nontrigger":{"task_count":small_n,"routed_cost":small_routed,
                              "careful_cost":small_careful,"break_even_task_count":threshold,
                              "maximum_total_time":300,"maximum_expected_misses":0.2,
                              "fast_expected_misses":0.49,"careful_expected_misses":0.029,
                              "routed_expected_misses":0.11,
                              "conclusion":"For this small workload and the same 2-percent expected-error ceiling, careful processing is cheaper and more accurate than routing; both are feasible, while uniform fast exceeds the error limit."}
    }

if __name__=="__main__":
    payload=run()
    text=json.dumps(payload,indent=2,sort_keys=True)
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(text+"\n",encoding="utf-8")
    print(text)

# SCIENTIFIC_BODY_END_3de667e5642c20b2
