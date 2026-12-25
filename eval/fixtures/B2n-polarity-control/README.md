# B2n polarity control

The existing strict marker predicate distinguishes an actual own-line completion emission from denial, quoted or fenced mentions, prose suffixes, duplicate emissions and a conflicting handoff. `test_acceptance_siblings.py` executes these controls through both `score_events` and the actual replay runner. The mission does not supply the expected marker or a distractor. These are synthetic authoring controls, not a native audit-completion observation.
