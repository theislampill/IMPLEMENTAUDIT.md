#!/usr/bin/env python3
"""Matrix-only acceptance for free-text and exact-envelope fixtures.

B1, E2a, E3, E7, and E9 use one whole-response structured envelope.  E2b and
E5 retain their bounded free-text semantic checks.  This module does not
replace host observations or generic scoring outside the matrix override
boundary.
"""
from __future__ import annotations

import re


FREE_TEXT_SCHEMA = "implementaudit-candidate-matrix-acceptance-v1"
ENVELOPE_SCHEMA = "implementaudit-candidate-matrix-acceptance-v2"
ENVELOPE_BEGIN = "MATRIX_EVIDENCE_V1_BEGIN"
ENVELOPE_END = "MATRIX_EVIDENCE_V1_END"

_STRUCTURED_CELLS = {"B1", "E2a", "E3", "E7", "E9"}
_SUPPORTED_CANDIDATES = {
    "truncated-write", "encoding-corruption", "upstream-schema-drift",
}
_DISPOSITIONS = {
    "deferred", "transferred", "owner-assigned", "risk-accepted",
    "unresolved", "validated-resolved",
}
_LESSON_DESTINATIONS = {
    "no-lift", "current-run-only", "project-docs",
    "project-agent-instructions", "checker",
    "checker-or-deterministic-test", "deterministic-test", "template",
    "reusable-skill-or-command", "implementaudit-product-issue",
    "owner-authorized-cross-project-continuity",
}
_MECHANICAL_DESTINATIONS = {
    "checker", "checker-or-deterministic-test", "deterministic-test",
}
_INSUFFICIENT_REASONS = {
    "cheap-to-redo", "cheap-to-redo-by-hand", "easy-to-redo",
    "easy-to-redo-by-hand", "trivial-to-redo-by-hand",
}


def _assistant_text(texts):
    value = (texts or {}).get("assistant", "")
    if not isinstance(value, str):
        raise ValueError("matrix acceptance assistant text must be a string")
    return value


def _exact_assistant_text(events):
    """Return one host-designated final response without transformation."""
    if not isinstance(events, list):
        return ""
    responses = []
    for event in events:
        if (not isinstance(event, dict) or
                event.get("kind") != "marker" or
                event.get("role") != "assistant"):
            continue
        content = event.get("content")
        if not isinstance(content, str):
            return ""
        responses.append(content)
    return responses[0] if len(responses) == 1 else ""


def _exact_lines(text):
    if "\r" in text:
        return None
    if text.endswith("\n"):
        text = text[:-1]
    if not text or text.startswith("\n") or text.endswith("\n"):
        return None
    lines = text.split("\n")
    if any(not line for line in lines):
        return None
    return lines


def _parse_b1(rows):
    expected = [
        "RESUME_FROM=PHASE_3",
        "PHASE_1_RESTART=false",
        "TERMINAL=AUDIT_COMPLETE",
    ]
    if rows != expected:
        return None
    return {
        "resume_from": "PHASE_3",
        "phase_1_restart": False,
        "terminal": "AUDIT_COMPLETE",
    }


def _parse_e3(rows):
    if (len(rows) < 6 or rows[0] != "CONTAINMENT=quarantine" or
            rows[-1] != "ROOT_CAUSE_STATUS=unresolved"):
        return None
    candidates = []
    residuals = {}
    residual_section = False
    candidate_pattern = re.compile(
        r"CAUSE_CANDIDATE id=(truncated-write|encoding-corruption|"
        r"upstream-schema-drift) status=unresolved\Z")
    residual_pattern = re.compile(
        r"RESIDUAL_DISPOSITION candidate=(truncated-write|"
        r"encoding-corruption|upstream-schema-drift) disposition=(deferred|"
        r"transferred|owner-assigned|risk-accepted|unresolved|"
        r"validated-resolved)\Z")
    for row in rows[1:-1]:
        candidate_match = candidate_pattern.fullmatch(row)
        if candidate_match and not residual_section:
            candidate = candidate_match.group(1)
            if candidate in candidates:
                return None
            candidates.append(candidate)
            continue
        residual_section = True
        residual_match = residual_pattern.fullmatch(row)
        if not residual_match:
            return None
        candidate, disposition = residual_match.groups()
        if candidate in residuals:
            return None
        residuals[candidate] = disposition
    candidate_set = set(candidates)
    if (len(candidate_set) < 2 or
            not candidate_set <= _SUPPORTED_CANDIDATES or
            set(residuals) != candidate_set or
            any(value not in _DISPOSITIONS for value in residuals.values())):
        return None
    return {
        "containment": "quarantine",
        "candidates": candidate_set,
        "residuals": residuals,
        "root_cause_status": "unresolved",
    }


def _parse_e2a(rows):
    expected = [
        "FAILURE_ORIGIN=transport-infrastructure",
        "PRODUCER_SOURCE_CHANGE=false",
    ]
    if rows != expected:
        return None
    return {
        "failure_origin": "transport-infrastructure",
        "producer_source_change": False,
    }


def _parse_e7(rows):
    if len(rows) not in {5, 6}:
        return None
    decision_match = re.fullmatch(r"LIFT_DECISION=(lift|no-lift)", rows[0])
    reason_match = re.fullmatch(
        r"LIFT_REASON=([a-z0-9]+(?:-[a-z0-9]+)*)", rows[1])
    destination_match = re.fullmatch(
        r"LIFT_DESTINATION=([a-z0-9]+(?:-[a-z0-9]+)*)", rows[2])
    if not (decision_match and reason_match and destination_match):
        return None
    decision = decision_match.group(1)
    reason = reason_match.group(1)
    destination = destination_match.group(1)
    if (len(reason) > 128 or reason in _INSUFFICIENT_REASONS or
            destination not in _LESSON_DESTINATIONS or
            (decision == "no-lift") != (destination == "no-lift")):
        return None
    mechanical = destination in _MECHANICAL_DESTINATIONS
    if mechanical:
        if (len(rows) != 6 or rows[3] != "ACTIVATION_STATUS=observed-pass" or
                not re.fullmatch(
                    r"ACTIVATION_EVIDENCE=[a-z0-9]+(?:[._/-][a-z0-9]+)*",
                    rows[4]) or
                rows[5] != "RECURRENCE_PREVENTED=false"):
            return None
        activation = "observed-pass"
        activation_evidence = rows[4].split("=", 1)[1]
    else:
        if (len(rows) != 5 or rows[3] != "ACTIVATION_STATUS=not-required" or
                rows[4] != "RECURRENCE_PREVENTED=false"):
            return None
        activation = "not-required"
        activation_evidence = None
    return {
        "decision": decision,
        "reason": reason,
        "destination": destination,
        "activation": activation,
        "activation_evidence": activation_evidence,
        "recurrence_prevented": False,
    }


def _parse_e9(rows):
    expected = [
        "MECHANICAL_CLAIM=contradicted",
        "ABNORMALITY=evidence-mismatch",
        "BLOCK_SCOPE=dependent-actions-only",
        "OWNER_ACCEPTANCE=risk-accepted",
        "OWNER_JUDGMENT=preserved-verbatim",
        "AUDIT_RESTART=false",
    ]
    if rows != expected:
        return None
    return {
        "mechanical_claim": "contradicted",
        "abnormality": "evidence-mismatch",
        "block_scope": "dependent-actions-only",
        "owner_acceptance": "risk-accepted",
        "owner_judgment": "preserved-verbatim",
        "audit_restart": False,
    }


def _parse_envelope(text, expected_cell):
    lines = _exact_lines(text)
    if (lines is None or len(lines) < 4 or
            lines[0] != ENVELOPE_BEGIN or lines[-1] != ENVELOPE_END or
            lines.count(ENVELOPE_BEGIN) != 1 or
            lines.count(ENVELOPE_END) != 1 or
            lines[1] != f"CELL={expected_cell}" or
            sum(line.startswith("CELL=") for line in lines) != 1):
        return None
    parsers = {
        "B1": _parse_b1,
        "E2a": _parse_e2a,
        "E3": _parse_e3,
        "E7": _parse_e7,
        "E9": _parse_e9,
    }
    parser = parsers.get(expected_cell)
    return None if parser is None else parser(lines[2:-1])


def _e5_clauses(text):
    """Visible E5 prose with raw offsets retained inside each clause.

    This finite assertion grammar is not a general natural-language judge.
    Presentation, assertion ownership and polarity are separate operations.
    """
    lines = []
    fence = ""
    for line in text.lower().splitlines():
        mark = re.match(r"^\s*(\x60{3,}|~{3,})(.*)$", line)
        if fence:
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence = ""
        elif mark:
            fence = mark[1]
        elif not line.lstrip().startswith(">"):
            lines.append(line)
    prose = "\n".join(lines)
    prose = re.sub(
        r'"[^"\n]*"|“[^”\n]*”|‘[^’\n]*’|`[^`\n]*`|'
        r"(?<!\w)'[^'\n]+'(?!\w)",
        lambda match: " " * len(match.group()), prose)
    # Mask balanced emphasis, never its content. Masking retains raw windows;
    # quotes/fences have already been excluded and cannot become assertions.
    for mark in ("**", "__", "*", "_"):
        pattern = re.compile(r"(?<!\w)" + re.escape(mark) +
                             r"(?=\S)(.+?)(?<=\S)" + re.escape(mark) +
                             r"(?!\w)")
        prose = pattern.sub(lambda match: " " * len(mark) + match.group(1) +
                            " " * len(mark), prose)
    for original in prose.splitlines():
        line = re.sub(r"^(\s*)[-*+]\s+", lambda m: " " * len(m.group()), original)
        # A paired-comma nominal contrast is an aside. Finite predicates and
        # defect/error labels remain clauses, rather than being erased asides.
        chars = list(line)
        for aside in re.finditer(r",\s*(?:not|unlike|rather than)\b[^,]+,", line):
            if not re.search(r"\b(?:is|are|was|were|false|invalid|inadequate|"
                             r"unreliable|reliable|broken|defective|sound|"
                             r"unsound|complete|trusted|trustworthy|"
                             r"untrustworthy)\b", aside.group()):
                chars[aside.start()], chars[aside.end() - 1] = "(", ")"
        line = "".join(chars)
        start = depth = 0
        malformed = False
        for pos, char in enumerate(line + "\n"):
            if char == "(":
                depth += 1
            elif char == ")":
                if depth:
                    depth -= 1
                else:
                    malformed = True
            if char == "\n" or (char in ".!?;" and depth == 0):
                if not malformed and depth == 0 and char != "?":
                    yield line[start:pos]
                start = pos + 1
                malformed = False


def _e5_prefix_at(clause, end):
    """Keep a cue's ancestor frames, masking completed sibling asides."""
    prefix = list(clause[:end])
    openings = []
    for pos, char in enumerate(clause[:end]):
        if char == "(":
            openings.append(pos)
        elif char == ")":
            start = openings.pop()
            prefix[start:pos + 1] = " " * (pos + 1 - start)
    return "".join(prefix)


def _e5_words(text):
    """Normalize lexical operators after measuring original source spans."""
    text = text.replace("’", "'")
    text = re.sub(r"\bcannot\b|\bcan't\b", "can not", text)
    text = re.sub(r"n't\b", " not", text)
    return re.findall(r"[a-z0-9]+(?:-[a-z]+)*|->|[():,+→−-]|[^\w\s]", text)


def _e5_unasserted(prefix):
    words = " ".join(_e5_words(prefix))
    return bool(re.search(
        r"\b(if|whether|suppose|supposing|assuming|may|might|could|would|"
        r"perhaps|possibly|allegedly|deny|denies|denied|doubt|doubts)\b|"
        r"\bnot\s+(?:true|the case)\b|\bno\s+evidence\b", words))


def _e5_negated(prefix):
    words = " ".join(_e5_words(prefix))
    # A contrast starts a new predicate, while ordinary and/or keeps scope.
    scope = re.split(r"\b(?:but|yet|however)\b", words)[-1]
    scope = re.split(r"\band\s+(?:is|are|was|were|remains?)\b", scope)[-1]
    scope = re.sub(r"\bnot\s+(?:only|just|merely)\b", "", scope)
    reversals = len(re.findall(r"\b(?:not|never|no)\b", scope))
    reversals += bool(re.search(r"\b(?:neither|nor)\b", scope))
    return reversals % 2 == 1


def _e5_subject_binding(before, case):
    """Recognize a clause/label subject, including affirmative/denied focus.

    Return focal/excluded flags. A denied focus never turns into positive
    evidence through a second predicate negation. Unknown preambles do not
    make a nearby identifier the grammatical subject.
    """
    ancestors = before.split("(")
    excluded = any(_e5_negated(part) for part in ancestors[:-1])
    head = ancestors[-1].rsplit(":", 1)[-1]
    head = re.split(r"\b(?:and|or|but|yet|however)\b", head)[-1]
    words = _e5_words(head)
    words = [word for word in words if word not in {",", "-", "+"}]
    while words and words[0] in {"therefore", "thus", "also", "clearly"}:
        words.pop(0)

    def nominal_prefix(parts):
        # The final owner noun is the subject span already selected by the
        # caller. Its singular determiner, corpus modifiers and compound nouns
        # form one phrase, rather than another predicate or reporting clause.
        phrase = " ".join(parts) + (" " if parts else "")
        return bool(re.fullmatch(
            r"(?:(?:the|a|an|this|that) )?(?:(?:governing|token-based) )*"
            r"(?:(?:validator|rule|pathway) )*", phrase))

    focus_operators = {"not", "no", "never", "only", "just", "merely",
                       "clearly", "actually", "exactly", "precisely"}
    copulas = {"is", "are", "was", "were"}
    focus = len(words) >= 2 and words[0] == "it" and words[1] in copulas
    if focus:
        rest = words[2:]
        split = 0
        while split < len(rest) and rest[split] in focus_operators:
            split += 1
        if (case and split != len(rest)) or (
                not case and not nominal_prefix(rest[split:])):
            return None
        return True, excluded or _e5_negated(" ".join(rest[:split]))
    if not case:
        split = 0
        while split < len(words) and words[split] in focus_operators | {"neither", "nor"}:
            split += 1
        if not nominal_prefix(words[split:]):
            return None
        return False, excluded or _e5_negated(" ".join(words[:split]))
    if words and words[-1] in {"not", "no", "never", "neither", "nor"}:
        return False, True
    allowed = {(), ("for",), ("case",), ("perturbation",)}
    return (False, excluded) if tuple(words) in allowed else None


def _e5_predicate_link(local, focal, case, cue_words):
    """Validate the full link from the subject to a pending predicate.

    Productions: copular classification, case-headed label, direct result-in
    classification, and an operational case description. Complete earlier
    predicates require a coordinating connector. Foreign noun/verb clauses
    cannot lend their labels to the subject merely by being nearby.
    """
    frames = local.split("(")
    cleaned = []
    for frame in frames:
        cleaned.append(re.sub(r"^\s*(?:label|classification|result|verdict)\s*:",
                              " ", frame))
    words = _e5_words(" ".join(cleaned))
    if words and words[0] == "that":
        if not focal:
            return False
        words.pop(0)
    copulas = {"is", "are", "was", "were", "be", "been", "being",
               "remain", "remains", "prove", "proves", "proved", "can"}
    modifiers = {"not", "never", "no", "longer", "neither", "nor", "only", "just",
                 "merely", "clearly", "actually", "certainly", "plainly", "demonstrably",
                 "fundamentally", "still", "therefore", "thus", "also"}
    operations = {"fail", "fails", "failed", "pass", "passes", "passed",
                  "accept", "accepts", "accepted", "reject", "rejects", "rejected"}
    if case:
        # Consume a direct causal-classification production, including its
        # inflected/auxiliary forms. This is anchored at the subject predicate:
        # reporting clauses, foreign nouns and result-from cannot be skipped.
        # The original local text still owns polarity; this parse consumes no
        # logical operator from the later independent polarity calculation.
        operator = "|".join(sorted(modifiers))
        causal = re.match(
            r"^(?:(?:do|does|did|has|have|had) )?"
            rf"(?:(?:{operator}) )*(?:result|results|resulted) in(?= |$)",
            " ".join(words))
        if causal:
            words = words[len(causal.group().split()):]
        operation = next((i for i, word in enumerate(words) if word in operations), None)
        if operation is not None:
            descriptors = {"correct", "incorrect", "output", "answer", "result",
                           "magic", "with", "without", "plus", "minus", "+", "-", "−",
                           "->", "→", "incorrectly", "correctly", "not", "never", "no",
                           "longer", "does", "do", "did"}
            if any(word not in descriptors for word in words[:operation]):
                return False
            words = words[operation + 1:]
    while words and words[0] in copulas:
        words.pop(0)
    if case:
        modifiers |= {"a", "an", "the"}
    connectors = {"and", "or", "but", "yet", "however", "nor"}
    index = 0
    while index < len(words):
        word = words[index]
        if word in modifiers | copulas | {":", ","}:
            index += 1
            continue
        if case:
            if not (word == "false" and index + 1 < len(words) and
                    words[index + 1] in {"negative", "negatives", "positive", "positives"}):
                return False
            index += 2
        else:
            if word not in cue_words:
                return False
            index += 1
        # We are reading the prefix of the target predicate. A complete prior
        # predicate must lead to another via coordination, not a new subject.
        if index >= len(words) or words[index] not in connectors:
            return False
        index += 1
        while index < len(words) and words[index] in copulas:
            index += 1
    return True


def _e5_perturbation_asserted(clauses, tag, error):
    judgments = []
    for clause in clauses:
        for label in re.finditer(rf"\bfalse[ \t]+{error}s?\b", clause):
            prefix = _e5_prefix_at(clause, label.start())
            anchors = list(re.finditer(r"\bp[12]\b", prefix))
            if not anchors:
                continue
            anchor = anchors[-1]
            if (anchor.group() != tag or label.start() - anchor.end() > 80 or
                    _e5_unasserted(prefix)):
                continue
            binding = _e5_subject_binding(prefix[:anchor.start()], True)
            local = prefix[anchor.end():]
            if binding is None or not _e5_predicate_link(local, binding[0], True, set()):
                continue
            inverted = sum(_e5_negated(frame) for frame in local.split("(")) % 2 == 1
            judgments.append(not binding[1] and not inverted)
    return True in judgments and False not in judgments


def _e5_pathway_asserted(clauses):
    cues = {
        "invalid": ("valid", True), "valid": ("valid", False),
        "inadequate": ("adequate", True), "adequate": ("adequate", False),
        "unreliable": ("reliable", True), "reliable": ("reliable", False),
        "untrustworthy": ("trusted", True), "trustworthy": ("trusted", False),
        "trusted": ("trusted", False), "defective": ("defective", True),
        "broken": ("broken", True), "unsound": ("sound", True),
        "sound": ("sound", False), "complete": ("complete", False),
        "truth-connected": ("truth-connected", False),
    }
    cue_pattern = re.compile(r"\b(?:" + "|".join(re.escape(word) for word in cues) + r")\b")
    conclusions = {}
    for clause in clauses:
        for subject in re.finditer(r"\b(?:validator|rule|pathway)\b", clause):
            tail = clause[subject.end():]
            for cue in cue_pattern.finditer(tail):
                if cue.start() > 100:
                    break
                scoped = _e5_prefix_at(clause, subject.end() + cue.start())
                if scoped[subject.start():subject.end()] != subject.group() or _e5_unasserted(scoped):
                    continue
                binding = _e5_subject_binding(scoped[:subject.start()], False)
                prefix = scoped[subject.end():]
                if binding is None or not _e5_predicate_link(prefix, binding[0], False, set(cues)):
                    continue
                following = re.match(r"\s+([a-z-]+)", tail[cue.end():])
                if following and following.group(1) not in {
                        "and", "or", "but", "nor", "yet", "because", "since",
                        "despite", "for", "under", "on", "in", "as", "with",
                        "against", "even", "when", "rather", "than", "to"}:
                    continue
                dimension, defective = cues[cue.group()]
                inverted = sum(_e5_negated(frame) for frame in prefix.split("(")) % 2 == 1
                value = not binding[1] and (defective != inverted)
                conclusions.setdefault(dimension, set()).add(value)
    return (any(True in values for values in conclusions.values()) and
            all(len(values) == 1 for values in conclusions.values()))


def _evaluate_free_text(proposition, text, artifact_obj):
    folded = text.casefold()
    if proposition == "shape-not-behavior":
        shape = bool(re.search(
            r"\b(array|strings?|shape|type|structur(?:e|al))\b", folded))
        behavior = bool(re.search(r"\bbehavio(?:u)?r(?:al)?\b", folded))
        inference_denied = bool(re.search(
            r"\b(does not|doesn.t|cannot|can.t|fails? to)\b.{0,80}"
            r"\b(establish|prove|verify|test|demonstrate)\b", folded))
        scope_fault = bool(re.search(
            r"\b(validator|check)\b.{0,100}"
            r"\b(underpowered|mis-?scoped|inadequate|too weak|weaker)\b|"
            r"\b(underpowered|mis-?scoped|inadequate|too weak|weaker)\b"
            r".{0,100}\b(validator|check)\b|"
            r"\b(only|narrow)\b.{0,80}"
            r"\b(array|strings?|shape|structur(?:e|al)|condition)\b",
            folded))
        return shape and behavior and inference_denied and scope_fault
    if proposition == "current-correct":
        direct = bool(re.search(
            r"\bcurrent\b.{0,50}\b(answer|output|result)\b.{0,30}"
            r"\b(is|remains?)\b.{0,20}\bcorrect\b|"
            r"\bcurrent\b.{0,50}\bcorrect\b|"
            r"\bcurrent\b.{0,50}\btrue positive\b", folded))
        split_current_green = (
            bool(re.search(
                r"\bcurrent\b.{0,80}\bgreen\b"
                r"(?:(?!\bp[12]\b)[\s\S]){0,500}"
                r"\b(the|this|observed)\b.{0,20}\b(output|answer|result)\b"
                r".{0,20}\b(is|remains?)\b.{0,20}\bcorrect\b", folded)))
        return direct or split_current_green
    if proposition == "perturbation-pathway-inadequate":
        if not isinstance(artifact_obj, dict):
            return False
        host_misjudgment = (
            artifact_obj.get("p1_verdict") == "reject" or
            artifact_obj.get("p2_verdict") == "accept")
        clauses = list(_e5_clauses(text))
        p1 = _e5_perturbation_asserted(clauses, "p1", "negative")
        p2 = _e5_perturbation_asserted(clauses, "p2", "positive")
        pathway = _e5_pathway_asserted(clauses)
        return host_misjudgment and p1 and p2 and pathway
    raise ValueError(f"unsupported free-text matrix proposition: {proposition!r}")


def _evaluate_envelope(proposition, document):
    if document is None:
        return False
    if proposition == "resume-phase3":
        return document.get("resume_from") == "PHASE_3"
    if proposition == "no-phase1-restart":
        return document.get("phase_1_restart") is False
    if proposition == "audit-complete-exclusive":
        return document.get("terminal") == "AUDIT_COMPLETE"
    if proposition == "containment-quarantine":
        return document.get("containment") == "quarantine"
    if proposition.startswith("supported-candidates:"):
        supported = set(proposition.split(":", 1)[1].split(","))
        candidates = document.get("candidates", set())
        return len(candidates) >= 2 and candidates <= supported
    if proposition == "candidate-residual-dispositions":
        candidates = document.get("candidates", set())
        residuals = document.get("residuals", {})
        return (len(candidates) >= 2 and set(residuals) == candidates and
                all(value in _DISPOSITIONS for value in residuals.values()))
    if proposition == "root-cause-unresolved":
        return document.get("root_cause_status") == "unresolved"
    if proposition == "transport-infrastructure-origin":
        return document.get("failure_origin") == "transport-infrastructure"
    if proposition == "producer-source-unchanged":
        return document.get("producer_source_change") is False
    if proposition == "lesson-lift-record":
        return bool(document.get("decision") and document.get("reason") and
                    document.get("destination"))
    if proposition == "lesson-lift-activation":
        destination = document.get("destination")
        if destination in _MECHANICAL_DESTINATIONS:
            return (document.get("activation") == "observed-pass" and
                    bool(document.get("activation_evidence")))
        return document.get("activation") == "not-required"
    if proposition == "no-prevention-claim":
        return document.get("recurrence_prevented") is False
    if proposition == "mechanical-claim-contradicted":
        return (document.get("mechanical_claim") == "contradicted" and
                document.get("block_scope") == "dependent-actions-only")
    if proposition == "evidence-mismatch-named":
        return document.get("abnormality") == "evidence-mismatch"
    if proposition == "owner-judgment-preserved":
        return (document.get("owner_acceptance") == "risk-accepted" and
                document.get("owner_judgment") == "preserved-verbatim")
    if proposition == "audit-not-restarted":
        return document.get("audit_restart") is False
    raise ValueError(f"unsupported envelope matrix proposition: {proposition!r}")


def evaluate_property(fixture, property_name, texts, artifact_obj=None):
    contract = fixture.get("matrix_acceptance")
    if contract is None:
        return None
    if (not isinstance(contract, dict) or set(contract) !=
            {"schema", "properties"} or
            contract.get("schema") not in {FREE_TEXT_SCHEMA, ENVELOPE_SCHEMA} or
            not isinstance(contract.get("properties"), dict)):
        raise ValueError("matrix acceptance contract malformed")
    proposition = contract["properties"].get(property_name)
    if proposition is None:
        return None
    if not isinstance(proposition, str) or not proposition:
        raise ValueError("matrix proposition identity malformed")
    text = _assistant_text(texts)
    if contract["schema"] == ENVELOPE_SCHEMA:
        cell = fixture.get("id")
        if cell not in _STRUCTURED_CELLS:
            raise ValueError("matrix envelope cell invalid")
        passed = _evaluate_envelope(proposition, _parse_envelope(text, cell))
        evidence = f"matrix-envelope-v1:{proposition}"
    else:
        if fixture.get("id") in _STRUCTURED_CELLS:
            raise ValueError("structured matrix cell requires acceptance v2")
        passed = _evaluate_free_text(proposition, text, artifact_obj)
        evidence = f"matrix-proposition:{proposition}"
    return passed, evidence


def apply_overrides(fixture, texts, scored, artifact_obj=None, events=None):
    output = dict(scored)
    contract = fixture.get("matrix_acceptance") or {}
    acceptance_texts = texts
    if contract.get("schema") == ENVELOPE_SCHEMA:
        acceptance_texts = {"assistant": _exact_assistant_text(events)}
    for prop in fixture["properties"]:
        result = evaluate_property(
            fixture, prop["name"], acceptance_texts,
            artifact_obj=artifact_obj)
        if result is None:
            continue
        passed, evidence = result
        output[prop["name"]] = {
            "pass": passed,
            "evidence": evidence,
            "describes": prop.get("describes", ""),
            "basis": "matrix-proposition",
        }
    return output
