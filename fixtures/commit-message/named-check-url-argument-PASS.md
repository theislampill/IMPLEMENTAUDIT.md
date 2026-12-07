fix(message): retain arguments in command evidence

Finding: #290 permits named commands with their exit status.
Countermeasure: preserve colon-bearing arguments in the structural anchor.
Evidence: curl-check --url https://example.invalid exit 0
