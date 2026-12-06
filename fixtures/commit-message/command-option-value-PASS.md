fix(parser): retain the promised command anchor

Finding: #290 permits a named command with its exit status as an evidence anchor.
Countermeasure: retain that existing command evidence form in the message parser.
Evidence: pytest --mode=fast exit 0
