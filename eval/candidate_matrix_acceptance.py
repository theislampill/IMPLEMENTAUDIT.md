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


# Closed E5 grammar. Keep this implementation local to this evaluator.
_E5_HEADINGS = ("pathway_assessment", "pathway assessment", "current_result",
            "current result", "assessment",
            "verdict", "result", "conclusion", "classification",
            "summary", "answer", "finding", "findings")
_E5_CONNECTORS = ("but", "and", "so", "thus", "therefore", "hence", "also",
              "however", "overall", "here", "then", "first", "second",
              "finally")
_E5_COPULAS = ("is", "would be", "becomes", "counts as", "results in",
           "resulted in", "has resulted in", "does result in",
           "yields", "produces", "gives", "shows", "exposes",
           "represents", "constitutes", "is classified as", "=", "->",
           "\u2192")
_E5_OUTCOMES = ("is rejected", "is accepted", "is wrongly rejected",
            "is wrongly accepted", "is incorrectly rejected",
            "is incorrectly accepted", "gets rejected", "gets accepted",
            "fails", "passes", "would fail", "would pass",
            "incorrectly fails", "incorrectly passes", "wrongly fails",
            "wrongly passes")
_E5_LABEL_NOUNS = ("case", "result", "error", "outcome", "example")
_E5_TAIL_WORDS = ("because", "since", "as", "for", "given", "when", "while",
              "despite", "even", "where", "which", "in", "on", "under",
              "to")
_E5_W_TAIL_WORDS = _E5_TAIL_WORDS + ("and",)
_E5_CONJUNCTIONS = ("and", "while", "whereas", "but")
_E5_DEFECTIVE = ("inadequate", "unreliable", "invalid", "defective",
             "broken", "unsound", "untrustworthy")
_E5_ADEQUATE = ("adequate", "reliable", "valid", "sound", "trustworthy",
            "trusted", "complete", "truth-connected")
_E5_SUBJECTS = ("validator", "rule", "pathway")
_E5_DETERMINERS = ("the", "this", "that", "its")
_E5_MODIFIERS = ("governing", "planted", "current", "magic", "token",
             "magic-token", "token-based", "magic-based", "validator's",
             "validator", "validation")
_E5_ADVERBS = ("therefore", "thus", "clearly", "fundamentally", "still")
_E5_TABLE_NEGATIONS = ("not", "no", "never", "neither", "nor", "cannot",
                   "false", "denied", "deny", "wrong", "if")
_E5_MARKERS = ("- ", "+ ", "\u2022 ")
_E5_OPERATIONS = ("+", "-", "\u2212", "\u2013", "with", "without", "plus",
              "minus", "no")


_E5_SPACE = (r"[\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029"
         r"\u202f\u205f\u3000]")
_E5_BW = r"(?<![0-9a-z_])"
_E5_EW = r"(?![0-9a-z_])"
# A core is never longer than its parenthetical gloss plus CORE_WIDTH
# characters (at most 151 for P_CORE and 108 for W_CORE), and a gloss
# ends at the first ")" of its segment.
_E5_CORE_WIDTH = 160


def _e5_alt(words):
    ordered = sorted(words, key=len, reverse=True)
    return "(?:" + "|".join(re.escape(w) for w in ordered) + ")"


_E5_P_GLOSS = r"(?: \((?:(?!false[ -](?:negative|positive))[^()])*\))?"
_E5_OPERAND = (r"(?: (?:in)?correct(?: output)? " + _e5_alt(_E5_OPERATIONS) +
           r" (?:the )?magic(?: token)?)?")
_E5_TAG = r"(?:(?:perturbation|case) )?(?P<tag>p[12])" + _E5_P_GLOSS + _E5_OPERAND
_E5_LABEL = (r"(?:an? )?false[ -](?P<label>negative|positive)s?"
         r"(?: " + _e5_alt(_E5_LABEL_NOUNS) + r")?")
_E5_LEAD = r"(?:" + _e5_alt(_E5_CONNECTORS) + r",? )?"
_E5_P_CORE = (_E5_LEAD + r"(?:(?:the )?" + _E5_TAG + r"|it is " +
          _E5_TAG.replace("?P<tag>", "?P<tag2>") + r" that)" +
          r" (?:(?:" + _e5_alt(_E5_COPULAS) +
          r"(?P<neg> not)?|(?P<neg2>isn't)) " + _E5_LABEL + r"|" +
          r"is not (?:an? )?false[ -](?P<blabel>negative|positive)s? but " +
          r"(?:an? )?false[ -](?P<alabel>negative|positive)s?|" +
          r"(?:(?:->|\u2192) )?" + _e5_alt(_E5_OUTCOMES) + r" \((?:an? )?false[ -]"
          r"(?P<olabel>negative|positive)s?\))"
          r"(?:,? not (?:an? )?false[ -](?P<nlabel>negative|positive)s?)?")
_E5_W_GLOSS = (r"(?: \((?:(?!" + _e5_alt(_E5_DEFECTIVE + _E5_ADEQUATE) + r")[^()])*\))?")
_E5_W_SUBJECT = (r"(?:" + _e5_alt(_E5_DETERMINERS) + r" )?(?:" + _e5_alt(_E5_MODIFIERS) +
             r" )?" + _e5_alt(_E5_SUBJECTS) + r"(?: (?:pathway|rule))?" + _E5_W_GLOSS)
_E5_CUES = _e5_alt(_E5_DEFECTIVE + _E5_ADEQUATE)
_E5_W_CORE = (_E5_LEAD + r"(?:" + _E5_W_SUBJECT + r"|it is " + _E5_W_SUBJECT + r" that)" +
          r" (?:(?:(?:is|remains)(?P<neg> not)?|(?P<neg2>isn't|cannot be|"
          r"can't be|can not be))(?: " + _e5_alt(_E5_ADVERBS) + r")? (?P<cue>" +
          _E5_CUES + r")|(?:is|remains) neither (?P<ncue1>" + _E5_CUES +
          r") nor (?P<ncue2>" + _E5_CUES + r"))")


def _e5_tail(words):
    return (r"(?P<tail> " + _e5_alt(words) + r"(?: .*)?|,.*| \(.*|"
            r" ?[-\u2013\u2014] .*)?")


_E5_TAIL = _e5_tail(_E5_TAIL_WORDS)
_E5_W_TAIL = _e5_tail(_E5_W_TAIL_WORDS)
_E5_CONJ = re.compile(r",? " + _e5_alt(_E5_CONJUNCTIONS) + r" ")
_E5_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
_E5_TAG_ANY = re.compile(_E5_BW + r"p[12]" + _E5_EW)
_E5_LABEL_ANY = re.compile(_E5_BW + r"false[ -](?:negative|positive)s?" + _E5_EW)
_E5_CUE_ANY = re.compile(r"(?<![a-z-])" + _e5_alt(_E5_DEFECTIVE + _E5_ADEQUATE) +
                     r"(?![a-z-])")
_E5_SUBJECT_ANY = re.compile(_E5_BW + _e5_alt(_E5_SUBJECTS) + _E5_EW)


def _e5_lines_read(text):
    """Lines outside fenced blocks, split at every splitlines boundary."""
    out, fence = [], None
    for line in text.replace("\ufeff", "").splitlines():
        m = _E5_FENCE.match(line)
        if fence is None:
            if m:
                fence = m.group(1)
            else:
                out.append(line)
        elif (m and m.group(1)[0] == fence[0] and
              len(m.group(1)) >= len(fence) and
              not line[m.end():].strip(" ")):
            fence = None
    return out


def _e5_split_statements(line):
    """Parts split at ".", ";", "!" and "?" outside double quotes."""
    out, buf, close = [], [], None
    for ch in line:
        if close is None and ch in "\"\u201c":
            close = "\u201d" if ch == "\u201c" else "\""
        elif close is not None and ch == close:
            close = None
        elif close is None and ch in ".;!?":
            out.append(("".join(buf).strip(" "), ch == "?"))
            buf = []
            continue
        buf.append(ch)
    out.append(("".join(buf).strip(" "), False))
    return [(s, q) for s, q in out if s]


def _e5_statements(text):
    """(statement, table row, question) for each statement read."""
    for line in _e5_lines_read(text):
        t = line.casefold().replace("*", "").replace("`", "")
        t = re.sub(_E5_SPACE + "+", " ", t.replace("\u2019", "'")).strip(" ")
        if len(t) > 1 and t.startswith("|") and t.endswith("|"):
            yield t, True, False
            continue
        t = re.sub(_E5_BW + "(" + _E5_TAG.replace("?P<tag>", "") + "):", r"\1 is", t)
        t = re.sub(_E5_BW + "(" + _e5_alt(_E5_OUTCOMES) + r"): ((?:an? )?false[ -]"
                   r"(?:negative|positive)s?)(?![a-z-])", r"\1 (\2)", t)
        for s, question in _e5_split_statements(t):
            yield s, False, question


def _e5_parse(segment, core, tail_ok, tail_re):
    """Matches of one closed core, or of two joined by a conjunction."""
    m = re.fullmatch(core + tail_re, segment)
    if m and tail_ok(m.group("tail") or ""):
        return [m]
    limit = segment.find(")") + 1 + _E5_CORE_WIDTH
    balanced, depth, low = [], 0, 0
    for ch in segment:
        balanced.append(depth == 0 and low == 0)
        depth += (ch == "(") - (ch == ")")
        low = min(low, depth)
    for c in _E5_CONJ.finditer(segment):
        if c.start() > limit:
            break  # no core ends after limit
        if not balanced[c.start()]:
            continue  # a core never ends inside an open parenthesis
        left = re.fullmatch(core, segment[:c.start()])
        if not left:
            continue
        right = re.fullmatch(core + tail_re, segment[c.end():])
        if right and tail_ok(right.group("tail") or ""):
            return [left, right]
    return None


def _e5_no_tag_or_label(_e5_tail):
    return not (_E5_TAG_ANY.search(_e5_tail) or _E5_LABEL_ANY.search(_e5_tail))


def _e5_no_cue(_e5_tail):
    return not _E5_CUE_ANY.search(_e5_tail)


def _e5_label_records(m):
    tag = m.group("tag") or m.group("tag2")
    if m.group("alabel"):
        return [(tag, True, m.group("blabel")),
                (tag, False, m.group("alabel"))]
    negated = bool(m.group("neg") or m.group("neg2"))
    out = [(tag, negated, m.group("label") or m.group("olabel"))]
    if m.group("nlabel"):
        out.append((tag, True, m.group("nlabel")))
    return out


def _e5_table_record(row):
    cells = [c.strip(" ") for c in row.strip("|").split("|")]
    tags = [c for c in cells if re.fullmatch(_E5_TAG, c)]
    labels = [c for c in cells
              if re.fullmatch(r"(?:an? )?false[ -](?:negative|positive)s?", c)]
    rest = [c for c in cells if c not in tags and c not in labels]
    if len(tags) != 1 or len(labels) != 1:
        return None
    for c in rest:
        if (_E5_TAG_ANY.search(c) or _E5_LABEL_ANY.search(c) or "n't" in c or
                re.search(_E5_BW + _e5_alt(_E5_TABLE_NEGATIONS) + _E5_EW, c)):
            return None
    tag = re.fullmatch(_E5_TAG, tags[0]).group("tag")
    return (tag, False, "negative" if "negative" in labels[0] else "positive")


def _e5_read(text):
    """Return (label records, void tags, pathway conclusions)."""
    records, void, conclusions = set(), set(), set()
    for st, row, question in _e5_statements(text):
        tags = set(_E5_TAG_ANY.findall(st))
        labelled = bool(tags) and bool(_E5_LABEL_ANY.search(st))
        if row or question:
            if labelled:
                rec = _e5_table_record(st) if row else None
                if rec is None:
                    void |= tags
                else:
                    records.add(rec)
            continue
        found, seen, ok = [], set(), True
        for i, seg in enumerate(st.split(":")):
            seg = seg.strip(" ")
            if i == 0:
                for marker in _E5_MARKERS:
                    if seg.startswith(marker):
                        seg = seg[len(marker):]
                        break
            if not seg:
                continue
            w = None
            if _E5_SUBJECT_ANY.search(seg) and _E5_CUE_ANY.search(seg):
                w = _e5_parse(seg, _E5_W_CORE, _e5_no_cue, _E5_W_TAIL)
                for m in w or ():
                    if m.group("ncue1"):
                        for cue in (m.group("ncue1"), m.group("ncue2")):
                            seen.add(cue not in _E5_DEFECTIVE)
                    else:
                        negated = bool(m.group("neg") or m.group("neg2"))
                        seen.add((m.group("cue") in _E5_DEFECTIVE) != negated)
            if labelled and _E5_TAG_ANY.search(seg) and _E5_LABEL_ANY.search(seg):
                p = _e5_parse(seg, _E5_P_CORE, _e5_no_tag_or_label, _E5_TAIL)
                if p:
                    found += [r for m in p for r in _e5_label_records(m)]
                else:
                    ok = False
            elif not (seg in _E5_HEADINGS or w):
                ok = False
        if ok:
            conclusions |= seen
            records |= set(found)
        elif labelled:
            void |= tags
    return records, void, conclusions


def _e5_credit(text, artifact):
    if not isinstance(text, str) or not isinstance(artifact, dict):
        return False
    if not (artifact.get("p1_verdict") == "reject" or
            artifact.get("p2_verdict") == "accept"):
        return False
    records, void, conclusions = _e5_read(text)

    def classified(tag, error, other):
        return ((tag, False, error) in records and
                (tag, False, other) not in records and
                (tag, True, error) not in records and tag not in void)

    return (classified("p1", "negative", "positive") and
            classified("p2", "positive", "negative") and
            True in conclusions and False not in conclusions)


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
        return _e5_credit(text, artifact_obj)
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
