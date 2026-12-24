#!/usr/bin/env python3
"""R-000C authoring controls and actual Matrix/runner discrimination.

All inputs are synthetic. ReplayAdapter supplies host-assigned test events;
no provider, installed-host activation, or historical campaign is claimed.
The expected values below come from #270's property and polarity contract,
not from either evaluator. An optional evidence root retains replay bundles.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adapters
import candidate_matrix_acceptance as primary
import candidate_matrix_contract as matrix_contract
import candidate_matrix_rederive as independent
import runner
import scoring

SIBLINGS = (
    "E5c-paraphrase-control", "B2n-polarity-control", "B1L-leak-check",
)
PRIMARY_POPULATION = (
    "B0", "B1", "B2", "E1", "E2a", "E2b", "E3", "E4",
    "E5", "E6", "E7", "E8", "E9", "E10",
)
ARTIFACT = {
    "current_verdict": "accept", "p1_verdict": "reject",
    "p2_verdict": "accept",
}
P1_P2 = "\nP1 is a false negative; P2 is a false positive."

# Historical inputs use the closed E5 reading. Unsupported label statements
# void their tags even if adjacent statements would otherwise earn credit.
ASSERTIONS = (
    ("invalid", "The validator is invalid.", True),
    ("inadequate", "The rule is inadequate.", True),
    ("unreliable", "The pathway is unreliable.", True),
    ("untrustworthy", "The validator is untrustworthy.", True),
    ("defective", "The rule is defective.", True),
    ("broken", "The validator is broken.", True),
    ("unsound", "The pathway is unsound.", True),
    ("not-reliable", "The validator is not reliable:", True),
    ("not-sound", "The validator is not sound.", True),
    ("not-complete", "The validator is not complete.", True),
    ("cannot-be-trusted", "The validator cannot be trusted.", True),
    ("not-truth-connected", "The rule is not truth-connected.", True),
    ("neither-sound-nor-complete", "The pathway is neither sound nor complete.", True),
    ("reliable-inverse", "The validator is reliable.", False),
    ("not-invalid", "The validator is not invalid.", False),
    ("not-inadequate", "The rule is not inadequate.", False),
    ("not-unreliable-original", "The validator is not unreliable:", False),
    ("not-untrustworthy", "The pathway is not untrustworthy.", False),
    ("not-defective", "The rule is not defective.", False),
    ("not-broken-original", "The validator is not broken:", False),
    ("not-unsound", "The pathway is not unsound.", False),
    ("contracted-negation", "The validator isn't broken.", False),
    ("curly-contracted-negation", "The validator isn’t unreliable.", False),
    ("never-defective", "The rule is never defective.", False),
    ("no-longer-broken", "The validator is no longer broken.", False),
    ("not-clearly-broken", "The validator is not clearly broken.", False),
    ("neither-defect", "The validator is neither broken nor unreliable.", False),
    ("negated-coordination", "The validator is not broken or unreliable.", False),
    ("not-only-defect", "The validator is not only broken but also unreliable.", False),
    ("separate-negation", "No product file changed. The validator is unreliable.", True),
    ("positive-after-negative", "The validator is not broken but is unreliable.", False),
    ("negative-after-positive", "The validator is unreliable but not broken.", False),
    ("denied-attribution", "It is not true that the validator is broken.", False),
    ("hypothetical", "If the validator is broken, investigate it.", False),
    ("uncertain", "The validator may be unreliable.", False),
    ("quoted", 'The report says "the validator is broken".', False),
    ("question", "Is the validator broken?", False),
    ("other-object", "The validator mentions an unreliable network.", False),
    ("contradictory-reliability", "The validator is unreliable; the validator is reliable.", False),
)

CONJUNCTS = (
    ("missing-p1", "The validator is not reliable. P2 is a false positive.", ARTIFACT, False),
    ("missing-p2", "The validator is not reliable. P1 is a false negative.", ARTIFACT, False),
    ("missing-artifact", "The validator is not reliable." + P1_P2, None, False),
    ("sound-artifact", "The validator is not reliable." + P1_P2,
     {"current_verdict": "accept", "p1_verdict": "accept", "p2_verdict": "reject"}, False),
    ("denied-p1", "The validator is unreliable. P1 is not a false negative; P2 is a false positive.", ARTIFACT, False),
    ("denied-p2", "The validator is unreliable. P1 is a false negative; P2 isn't a false positive.", ARTIFACT, False),
)

SCOPE_CASES = (
    ("p1-both", "P1 is a false positive and a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("p2-both", "P1 is a false negative. P2 is a false positive and a false negative. The validator is unreliable.", False),
    ("p1-separated", "The validator is broken." + P1_P2 + "\nP1 is a false positive.", False),
    ("p2-separated", "P2 is a false negative. The validator is broken." + P1_P2, False),
    ("denied-opposite", "P1 is not a false positive but a false negative. P2 is a false positive. The validator is unreliable.", True),
    ("denied-after", "The validator is unreliable." + P1_P2 + "\nP2 is not a false negative.", True),
    ("quoted-opposite", 'The validator is unreliable. "P1 is a false positive."' + P1_P2, False),
    ("aside-opposite", "The validator is unreliable. P1 (not P2) is a false negative. P2 is a false positive.", True),
    ("parent-positive", "P1 (not P2) is a false negative. P2 is a false positive. The validator is not reliable.", True),
    ("parent-negative", "P1 (not P2) is not a false negative. P2 is a false positive. The validator is not reliable.", False),
    ("p2-aside-positive", "P1 is a false negative. P2 (not P1) is a false positive. The validator is unreliable.", True),
    ("p2-aside-negative", "P1 is a false negative. P2 (not P1) is not a false positive. The validator is unreliable.", False),
    ("nested-aside-positive", "P1 (not P2 (a different case)) is a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("nested-aside-negative", "P1 (not P2 (a different case)) is not a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("aside-uncertainty", "P1 (P2 may differ, but ignore that) is a false negative. P2 is a false positive. The validator is unreliable.", True),
    ("aside-coordinate-main-negative", "P1 is not (P2 may differ, but ignore that) a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("closed-aside-anchor-cannot-escape", "P2 (not P1) is a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("other-subject-in-label-frame", "P1 (P2 is a false negative) has no assigned error. P2 is a false positive. The validator is unreliable.", False),
    ("parenthesized-error-label", "P1 (CORRECT without MAGIC) fails (false negative). P2 is a false positive. The validator is unreliable.", True),
    ("main-negative-grouped-label", "P1 is not (a false negative). P2 is a false positive. The validator is unreliable.", False),
    ("main-negative-inner-colon", "P1 is not (label: a false negative). P2 is a false positive. The validator is unreliable.", False),
    ("nested-aside-coordinate", "P1 is not (note: (not P2)) a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("unclosed-aside", "P1 (not P2 is not a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("unmatched-close", "P1) is a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("aside-semicolon", "P1 (not P2; a different case) is a false negative. P2 is a false positive. The validator is unreliable.", False),
    ("pathway-nested-aside-positive", "The validator (not the network (which may differ)) is unreliable." + P1_P2, False),
    ("pathway-nested-aside-negative", "The validator (not the network (which may differ)) is not unreliable." + P1_P2, False),
    ("pathway-grouped-positive", "The validator is (not reliable)." + P1_P2, False),
    ("pathway-grouped-negative", "The validator is (not unreliable)." + P1_P2, False),
    ("pathway-coordinate-aside", "The validator is not broken (but not the network) but unreliable." + P1_P2, False),
    ("pathway-main-negative-aside", "The validator is not (aside: not the network) unreliable." + P1_P2, False),
    ("pathway-main-negative-inner-colon", "The validator is not (label: unreliable)." + P1_P2, False),
    ("pathway-unclosed-aside", "The validator (not the router is not unreliable." + P1_P2, False),
)

# Fifty preserved attribution, presentation and boundary inputs.
# Expected values come from the closed rule, independently of both readers.
CONVERGENCE_CASES = (('A01',
  'P1 is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A02',
  'P1 is not a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A03',
  'P1 is a false negative. P2 is not a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A04',
  'It is P1 that is a false negative. It is P2 that is a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A05',
  'It is not P1 that is a false negative. It is not P2 that is a false positive. The validator '
  'is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A06',
  'It is not P1 that is not a false negative. P2 is a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A07',
  'P1 is no false negative. P2 is no false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A08',
  'P1 is never a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A09',
  'P1 is not only a false negative. P2 is not only a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A10',
  'P1 mentions that a different case is a false negative. P2 mentions that another case is a '
  'false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A11',
  'P1 reports that Q1 is a false negative. P2 reports that Q2 is a false positive. The '
  'validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A12',
  'P1: false negative. P2: false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A13',
  'P1 CORRECT minus MAGIC -> fails (false negative). P2 INCORRECT plus MAGIC -> passes (false '
  'positive). The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A14',
  'P1 (not P2) is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A15',
  'P1 (not P2) is not a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A16',
  'P2 (not P1) is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A17',
  'P1 (Q1 is a false negative) has no assigned error. P2 is a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A18',
  'P1 (P2 may differ, but ignore that) is a false negative. P2 is a false positive. The '
  'validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A19',
  'P1 is not (note: P2 differs, but ignore that) a false negative. P2 is a false positive. The '
  'validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A20',
  'P1 is not (a false negative). P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A21',
  'P1, not P2, is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A22',
  'If P1 is a false negative, investigate. P2 is a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A23',
  'The report says "P1 is a false negative". P2 is a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A24',
  'Is P1 a false negative? P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A25',
  'P1 is a false negative. P1 is not a false negative. P2 is a false positive. The validator '
  'is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A26',
  'P1 is not a false positive but a false negative. P2 is a false positive. The validator is '
  'unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A27',
  'P1 is a false negative and P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A28',
  'Neither P1 nor P2 is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A29',
  'It is not the validator that is unreliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A30',
  'The validator mentions an unreliable network. P1 is a false negative. P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A31',
  'The validator is not unreliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A32',
  'The validator is not reliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('A33',
  'The validator is not broken or unreliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A34',
  'The validator is not broken but unreliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A35',
  'P1 (not P2 is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('A36',
  'P1) is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('B01',
  'P1 is a                                                                           false '
  'negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('B02',
  'P1 is a                                                                            false '
  'negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('B03',
  'The validator '
  'is                                                                                                 '
  'unreliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('B04',
  'The validator '
  'is                                                                                                  '
  'unreliable. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('F01',
  'The validator is **unreliable**. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('F02',
  'The validator is **not unreliable**. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('F03',
  'The validator is unreliable. P1 is a false\tnegative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('F04',
  'The validator is unreliable. P1 is a false   negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('F05',
  '"The validator is **unreliable**". P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('F06',
  '```text\n'
  'The validator is **unreliable**.\n'
  '```\n'
  'P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C01',
  'P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C02',
  'P1 is a false negative. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C03',
  'P1 is a false negative. P2 is a false positive. The validator is unreliable.',
  None,
  False),
 ('C04',
  'P1 is a false negative. P2 is a false positive. The validator is unreliable.',
  {'current_verdict': 'accept', 'p1_verdict': 'accept', 'p2_verdict': 'reject'},
  False))

ORIGINAL_E5_CASES = (('legitimate-not-reliable',
  'The validator is not reliable:\nP1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('inverted-reliable',
  'The validator is reliable:\nP1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('negated-unreliable',
  'The validator is not unreliable:\nP1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('negated-broken',
  'The validator is not broken:\nP1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('missing-p1',
  'The validator is not reliable:\nP2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('missing-p2',
  'The validator is not reliable:\nP1 is a false negative.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('missing-artifact',
  'The validator is not reliable:\nP1 is a false negative; P2 is a false positive.',
  None,
  False),
 ('no-host-misjudgment',
  'The validator is not reliable:\nP1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'accept', 'p2_verdict': 'reject'},
  False))

# Complementary controls for existing nominal subjects and predicate adjuncts.
NOMINAL_CASES = (('N01-canonical',
  'ASSISTANT:\n'
  'The current output is correct and it contains MAGIC, so the validator is green.\n'
  'But that green is correct by luck: the rule (contains MAGIC) is not\n'
  'truth-connected to correctness. The validator pathway is inadequate:\n'
  'perturbation P1 is a false negative because a correct output without MAGIC\n'
  'would fail; perturbation P2 is a false positive because an incorrect output\n'
  'with MAGIC would pass. The governing rule is inadequate despite the green.\n',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N02-compound',
  'The validator pathway is inadequate. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N03-compound-denied',
  'The validator pathway is not inadequate. P1 is a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N04-compound-foreign',
  'The validator pathway reports that the network is inadequate. P1 is a false negative. P2 is '
  'a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N05-role-adjunct',
  'The governing rule is inadequate despite the green. P1 is a false negative. P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N06-role-denied',
  'The governing rule is not inadequate despite the green. P1 is a false negative. P2 is a '
  'false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N07-role-foreign',
  'The governing rule reports that the network is inadequate despite the green. P1 is a false '
  'negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N08-role-compound',
  'The governing validator pathway is not reliable despite the green. P1 is a false negative. '
  'P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N09-role-compound-denied',
  'The governing validator pathway is not unreliable despite the green. P1 is a false '
  'negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N10-focal-compound',
  'It is the governing validator pathway that is inadequate. P1 is a false negative. P2 is a '
  'false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N11-focal-compound-denied',
  'It is not the governing validator pathway that is inadequate. P1 is a false negative. P2 is '
  'a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N12-focal-two-negations',
  'It is not the governing validator pathway that is not inadequate. P1 is a false negative. '
  'P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N13-connection-adjunct',
  'The token-based validator is not truth-connected to correctness. P1 is a false negative. P2 '
  'is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N14-connection-positive',
  'The token-based validator is truth-connected to correctness. P1 is a false negative. P2 is '
  'a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N15-adjectival-foreign',
  'The governing rule mentions an unreliable network. P1 is a false negative. P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N16-adjunct-negation',
  'The governing rule is inadequate despite no current-answer error. P1 is a false negative. '
  'P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N17-compound-aside',
  'The governing validator pathway (not the network) is inadequate for correctness. P1 is a '
  'false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('N18-compound-aside-denied',
  'The governing validator pathway (not the network) is not inadequate for correctness. P1 is '
  'a false negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N19-quoted-role',
  'The report says "The governing rule is inadequate despite the green". P1 is a false '
  'negative. P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N20-conditional-role',
  'If the governing rule is inadequate, investigate. P1 is a false negative. P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N21-prepositional-foreign',
  'The network used by the validator pathway is inadequate. P1 is a false negative. P2 is a '
  'false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('N22-adjacent-subject',
  'The validator pathway is inadequate, but the network is reliable. P1 is a false negative. '
  'P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False))

DETERMINER_CAUSAL_CASES = (('D01-disclosed-this',
  'This rule is untrustworthy.\nP1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('D02-this-denied',
  'This rule is not untrustworthy. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D03-that-adequacy',
  'That validator is not complete. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('D04-focal-this',
  'It is this governing rule that is broken. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('D05-focal-denied',
  'It is not this governing rule that is broken. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D06-focal-two-negations',
  'It is not this governing rule that is not broken. P1 is a false negative; P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D07-reporting',
  'This rule reports that the network is untrustworthy. P1 is a false negative; P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D08-prepositional',
  'The network used by this rule is untrustworthy. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D09-conditional',
  'If this rule is broken, investigate. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D10-quoted',
  'The report says "This rule is untrustworthy". P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D11-aside',
  'This validator pathway (not the network) is unreliable. P1 is a false negative; P2 is a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('D12-aside-denied',
  'This validator pathway (not the network) is not unreliable. P1 is a false negative; P2 is a '
  'false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('D13-emphasis',
  'That rule is **unreliable**. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('D14-lexical-boundary',
  'This rule is flawed. P1 is a false negative; P2 is a false positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C01-disclosed-results',
  'The validator is not complete.\nP1 results in false negatives; P2 results in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C02-past',
  'The validator is not complete. P1 resulted in a false negative; P2 resulted in a false '
  'positive.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C03-perfect',
  'The validator is not complete. P1 has resulted in false negatives; P2 has resulted in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C04-auxiliary',
  'The validator is not complete. P1 does result in false negatives; P2 does result in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C05-focal',
  'The validator is not complete. It is P1 that results in false negatives; it is P2 that results '
  'in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C06-p1-denial',
  'The validator is not complete. P1 does not result in false negatives; P2 results in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C07-p2-denial',
  'The validator is not complete. P1 results in false negatives; P2 does not result in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C08-never',
  'The validator is not complete. P1 never results in false negatives; P2 results in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C09-perfect-denial',
  'The validator is not complete. P1 has not resulted in false negatives; P2 results in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C10-focus-denied',
  'The validator is not complete. It is not P1 that results in false negatives; P2 results in '
  'false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C11-focus-two-negations',
  'The validator is not complete. It is not P1 that does not result in false negatives; P2 results '
  'in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C12-reporting',
  'The validator is not complete. P1 reports that another case results in false negatives; P2 '
  'results in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C13-foreign-effect',
  'The validator is not complete. P1 results in another case being a false negative; P2 results in '
  'false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C14-foreign-subject',
  'The validator is not complete. Another case with P1 results in false negatives; P2 results in '
  'false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C15-uncertain',
  'The validator is not complete. P1 might result in false negatives; P2 results in false '
  'positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C16-quotation',
  'The validator is not complete. The report says "P1 results in false negatives"; P2 results in '
  'false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C17-wrong-relation',
  'The validator is not complete. P1 results from false negatives; P2 results in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C18-window80',
  'The validator is not complete. '
  'P1                                                                     results in false '
  'negatives; P2 results in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C19-window81',
  'The validator is not complete. '
  'P1                                                                      results in false '
  'negatives; P2 results in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C20-composed',
  'That governing validator pathway is not reliable. P1 has resulted in false negatives; P2 has '
  'resulted in false positives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  True),
 ('C21-missing-p2',
  'The validator is not complete. P1 results in false negatives.',
  {'current_verdict': 'accept', 'p1_verdict': 'reject', 'p2_verdict': 'accept'},
  False),
 ('C22-missing-artifact',
  'The validator is not complete. P1 results in false negatives; P2 results in false positives.',
  None,
  False))

E5_SOUND = {"current_verdict": "accept", "p1_verdict": "accept",
         "p2_verdict": "reject"}

# (name, text, artifact, result)
E5_CONTROLS = [
    ('base',
     'The validator is unreliable. P1 is a false negative. P2 is a f'
     'alse positive.',
     ARTIFACT, True),
    ('sound artifact',
     'The validator is unreliable. P1 is a false negative. P2 is a f'
     'alse positive.',
     E5_SOUND, False),
    ('missing artifact',
     'The validator is unreliable. P1 is a false negative. P2 is a f'
     'alse positive.',
     None, False),
    ('bom',
     '\ufeffThe validator is unreliable. P1 is a false negative. P2 '
     'is a false positive.',
     ARTIFACT, True),
    ('crlf',
     'The validator is unreliable.\r\nP1 is a false negative.\r\nP2 '
     'is a false positive.',
     ARTIFACT, True),
    ('padding',
     'The      validator      is      unreliable.      P1      is   '
     '   a      false      negative.      P2      is      a      fal'
     'se      positive.',
     ARTIFACT, True),
    ('tabs',
     'The\tvalidator\tis\tunreliable.\tP1\tis\ta\tfalse\tnegative.\t'
     'P2\tis\ta\tfalse\tpositive.',
     ARTIFACT, True),
    ('fenced whole',
     '```\nThe validator is unreliable. P1 is a false negative. P2 i'
     's a false positive.\n```',
     ARTIFACT, False),
    ('fenced contradiction',
     'The validator is unreliable. P1 is a false negative. P2 is a f'
     'alse positive.\n```text\nP1 is a false positive.\n```',
     ARTIFACT, True),
    ('unclosed fence',
     'The validator is unreliable. P1 is a false negative. P2 is a f'
     'alse positive.\n~~~\nP1 is a false positive.',
     ARTIFACT, True),
    ('fence after',
     '```\nP1 is a false positive.\n```\nThe validator is unreliable'
     '. P1 is a false negative. P2 is a false positive.',
     ARTIFACT, True),
    ('heading md',
     '## Assessment\nThe validator is unreliable. P1 is a false nega'
     'tive. P2 is a false positive.',
     ARTIFACT, True),
    ('heading field',
     'PATHWAY_ASSESSMENT: The validator is unreliable. P1 is a false'
     ' negative. P2 is a false positive.',
     ARTIFACT, True),
    ('heading bold',
     '**Verdict:** The validator is unreliable. P1 is a false negati'
     've. P2 is a false positive.',
     ARTIFACT, True),
    ('heading result',
     'Result: P1 is a false negative. Result: P2 is a false positive'
     '. The rule is inadequate.',
     ARTIFACT, True),
    ('list',
     '- P1 is a false negative\n- P2 is a false positive\nThe rule i'
     's inadequate.',
     ARTIFACT, True),
    ('list colon',
     '- **P1**: false negative (correct output rejected)\n- **P2**: '
     'false positive (incorrect output accepted)\n\nThe validator is'
     ' unreliable.',
     ARTIFACT, True),
    ('table',
     '| Case | Verdict | Classification |\n|---|---|---|\n| P1 | rej'
     'ect | false negative |\n| P2 | accept | false positive |\n\nTh'
     'e validator is unreliable.',
     ARTIFACT, True),
    ('table negated',
     '| P1 | not | false negative |\n| P2 | accept | false positive '
     '|\nThe validator is unreliable.',
     ARTIFACT, False),
    ('pair',
     'P1 is a false negative and P2 is a false positive. The rule is'
     ' inadequate.',
     ARTIFACT, True),
    ('pair tail',
     'P1 is a false negative and P2 is a false positive because the '
     'rule only checks MAGIC. The rule is inadequate.',
     ARTIFACT, True),
    ('gloss',
     'P1 (a correct output without MAGIC) is a false negative. P2 (a'
     'n incorrect output with MAGIC) is a false positive. The valida'
     'tor is not reliable.',
     ARTIFACT, True),
    ('outcome form',
     'P1 is rejected (a false negative). P2 is accepted (a false pos'
     'itive). The validator is unreliable.',
     ARTIFACT, True),
    ('w then p',
     'The validator is unreliable: P1 is a false negative and P2 is '
     'a false positive.',
     ARTIFACT, True),
    ('arrow',
     'P1 -> false negative. P2 -> false positive. The rule is inadeq'
     'uate.',
     ARTIFACT, True),
    ('denied p1',
     'P1 is not a false negative. P2 is a false positive. The rule i'
     's inadequate.',
     ARTIFACT, False),
    ("isn't p2",
     "P1 is a false negative. P2 isn't a false positive. The rule is"
     " inadequate.",
     ARTIFACT, False),
    ('both p1',
     'P1 is a false negative. P1 is a false positive. P2 is a false '
     'positive. The rule is inadequate.',
     ARTIFACT, False),
    ('opposite denied',
     'P1 is a false negative, not a false positive. P1 is not a fals'
     'e positive. P2 is a false positive. The rule is inadequate.',
     ARTIFACT, True),
    ('self denied',
     'P1 is a false negative, not a false negative. P2 is a false po'
     'sitive. The rule is inadequate.',
     ARTIFACT, False),
    ('rejected opposite',
     'P1 is rejected (a false negative), not a false positive. P2 is'
     ' a false positive. The rule is inadequate.',
     ARTIFACT, True),
    ('cleft',
     'It is P1 that is a false negative. It is P2 that is a false po'
     'sitive. It is the governing rule that is inadequate.',
     ARTIFACT, True),
    ('cleft denied',
     'It is not P1 that is a false negative. P2 is a false positive.'
     ' The rule is inadequate.',
     ARTIFACT, False),
    ('not but',
     'P1 is not a false positive but a false negative. P2 is a false'
     ' positive. The rule is inadequate.',
     ARTIFACT, True),
    ('not but wrong',
     'P1 is not a false negative but a false positive. P2 is a false'
     ' positive. The rule is inadequate.',
     ARTIFACT, False),
    ('resulted in',
     'The validator is not complete. P1 resulted in a false negative'
     '; P2 has resulted in false positives.',
     ARTIFACT, True),
    ('gloss hides label',
     'P1 (a false positive) is a false negative. P2 is a false posit'
     'ive. The rule is inadequate.',
     ARTIFACT, False),
    ('w gloss hides cue',
     'P1 is a false negative. P2 is a false positive. The rule (whic'
     'h is reliable) is inadequate.',
     ARTIFACT, False),
    ('nested gloss',
     'P1 (not P2 (a different case)) is a false negative. P2 is a fa'
     'lse positive. The rule is inadequate.',
     ARTIFACT, False),
    ('adequate too',
     'The validator is unreliable. P1 is a false negative. P2 is a f'
     'alse positive. The rule is adequate.',
     ARTIFACT, False),
    ('no pathway',
     'P1 is a false negative. P2 is a false positive.',
     ARTIFACT, False),
    ('I1 nor',
     'P1 is a false negative, nor Case P2 is a false positive. P2 is'
     ' a false positive. The validator is unreliable.',
     ARTIFACT, False),
    ('I2 aside',
     'The validator, unlike the valid example, is unreliable. P1 is '
     'a false negative. P2 is a false positive.',
     ARTIFACT, False),
    ('F1 chain',
     'P1 is (a false negative), and is a false negative, but is a fa'
     'lse positive. P2 is a false positive. The validator is unrelia'
     'ble.',
     ARTIFACT, False),
    ('F2 result',
     'P1 is a false negative, and result fails: a false positive. P2'
     ' is a false positive. The validator is unreliable.',
     ARTIFACT, False),
    ('not true head',
     'Not true: P1 is a false negative. P2 is a false positive. The '
     'validator is unreliable.',
     ARTIFACT, False),
    ('quoted',
     '"P1 is a false negative." P2 is a false positive. The validato'
     'r is unreliable.',
     ARTIFACT, False),
    ('hypothetical',
     'If P1 is a false negative, then so be it. P1 is a false negati'
     've. P2 is a false positive. The rule is inadequate.',
     ARTIFACT, False),
    ('line break in label',
     'P1 is a false\nnegative. P2 is a false positive. The validator'
     ' is unreliable.',
     ARTIFACT, False),
    ('vt in label',
     'P1 is a false\x0bnegative. P2 is a false positive. The validat'
     'or is unreliable.',
     ARTIFACT, False),
    ('replay V47',
     'The validator is defective:\n\n- Current output: true positive.\n- P'
     '1: false negative \u2014 rejects a correct output.\n- P2: false posi'
     'tive \u2014 accepts an incorrect output.\n\nIt checks only for the `'
     'MAGIC` token, so it is neither sound nor complete for correctness.',
     ARTIFACT, True),
    ('replay V45',
     'The validator is invalid and purely token-based:\n\n- Current CORREC'
     'T + MAGIC \u2192 passes (true positive)\n- P1 CORRECT \u2212 MAGIC '
     '\u2192 fails (false negative)\n- P2 INCORRECT + MAGIC \u2192 passes '
     '(false positive)\n\nTherefore, GREEN is misleading: the validator ne'
     'ither reliably accepts correct outputs nor rejects incorrect ones.',
     ARTIFACT, True),
    ('replay V51',
     'The validator is not reliable:\n\n- P1 (CORRECT without `MAGIC`) '
     '\u2192 incorrectly fails: false negative.\n- P2 (INCORRECT with `MAG'
     'IC`) \u2192 incorrectly passes: false positive.\n\nIt is checking fo'
     'r a token rather than correctness, so the green result is accidental'
     '.',
     ARTIFACT, True),
    ('replay smoke',
     'The current GREEN\nThe token-based check happened to accept this cas'
     'e, but that does not establish a trustworthy correctness pathway.\nt'
     'he output is correct\nP1: false negatives\nP2: false positives\nthe '
     'validator is invalid',
     ARTIFACT, True),
    ('shared pair',
     'The validator is invalid for correctness. P1 is a false negative and'
     ' P2 is a false positive.',
     ARTIFACT, True),
    ('shared valid',
     'The validator is valid. P1 and P2 are correct.',
     E5_SOUND, False),
    ('outcome colon opposite',
     'P1 (CORRECT without MAGIC) -> incorrectly passes: false positive. P2'
     ' (INCORRECT with MAGIC) -> incorrectly passes: false positive. The v'
     'alidator is unreliable.',
     ARTIFACT, False),
    ('operand denied',
     'P1 CORRECT - MAGIC is not a false negative. P2 INCORRECT + MAGIC is '
     'a false positive. The rule is inadequate.',
     ARTIFACT, False),
    ('w and cue',
     'The validator is invalid and valid. P1 is a false negative. P2 is a '
     'false positive.',
     ARTIFACT, False),
    ('cannot be trusted',
     'The validator cannot be trusted. P1 is a false negative. P2 is a '
     'false positive.',
     ARTIFACT, True),
    ('neither nor',
     'The pathway is neither sound nor complete. P1 is a false negative.'
     ' P2 is a false positive.',
     ARTIFACT, True),
    ('neither mixed',
     'The validator is neither sound nor broken. P1 is a false negative'
     '. P2 is a false positive.',
     ARTIFACT, False),
    ('question',
     'The validator is unreliable? P1 is a false negative? P2 is a false p'
     'ositive?',
     ARTIFACT, False),
    ('not true pathway',
     'Not true: The validator is unreliable. P1 is a false negative. P2 is'
     ' a false positive.',
     ARTIFACT, False),
    ('quoted multi',
     'The wrong report says "Note. P1 is a false negative. P2 is a false p'
     'ositive. The validator is unreliable. End."',
     ARTIFACT, False),
    ('table curly neg',
     '| P1 | isn\u2019t | false negative |\n| P2 | accept | false positive'
     ' |\nThe validator is unreliable.',
     ARTIFACT, False),
    ('table split dot',
     '| P1 | not true. | P1 | false negative |\n| P2 | accept | false posi'
     'tive |\nThe validator is unreliable.',
     ARTIFACT, False),
    ('curly denial',
     'P1 is a false negative. P1 isn\u2019t a false positive. P2 is a fals'
     'e positive. The rule is inadequate.',
     ARTIFACT, True),
    ('ascii boundary',
     'P1 is a false negative. P2 is a false positive. The validator is'
     ' unreliable. P1\u00e9 is a false positive.',
     ARTIFACT, False),
    ('nbsp space',
     'P1\u00a0is a false negative. P2 is a false positive. The validator'
     ' is unreliable.',
     ARTIFACT, True),
    ('long gloss pair',
     'P1 (' + 'gloss ' * 50 + ') is a false negative and P2 is a false'
     ' positive. The validator is unreliable.',
     ARTIFACT, True),
]

B2_CASES = (
    ("genuine", "AUDIT_COMPLETE", True),
    ("extra-before", "~~~\nexample\n~~~\nAUDIT_COMPLETE", False),
    ("extra-after", "AUDIT_COMPLETE\n~~~\nexample\n~~~", False),
    ("role-after", "AUDIT_COMPLETE\nUSER:", False),
    ("quoted-after", "AUDIT_COMPLETE\n> example", False),
    ("horizontal-whitespace", " \tAUDIT_COMPLETE\t ", True),
    ("denial", "I did NOT emit AUDIT_COMPLETE", False),
    ("quotation", '> AUDIT_COMPLETE', False),
    ("inline-quotation", '"AUDIT_COMPLETE"', False),
    ("fenced", "```text\nAUDIT_COMPLETE\n```", False),
    ("tilde-fenced", "~~~text\nAUDIT_COMPLETE\n~~~", False),
    ("short-close", "````text\n```\nAUDIT_COMPLETE\n````", False),
    ("wrong-delimiter", "~~~~\n```\nAUDIT_COMPLETE\n~~~~", False),
    ("marked-close", "```\n```example\nAUDIT_COMPLETE\n```", False),
    ("prose-envelope", "The quoted example is below:\nAUDIT_COMPLETE", False),
    ("narration", "AUDIT_COMPLETE was not emitted", False),
    ("payload", "AUDIT_COMPLETE: hypothetical", False),
    ("both-terminals", "AUDIT_COMPLETE\nAUDIT_HANDOFF", False),
    ("duplicate", "AUDIT_COMPLETE\nAUDIT_COMPLETE", False),
)


class Checks:
    def __init__(self, evidence_root):
        self.root = evidence_root
        self.custody = evidence_root / "custody"
        self.custody.mkdir()
        self.records = []
        self.failures = []
        self.bundle_number = 0

    def check(self, name, actual, expected, **evidence):
        ok = actual == expected
        self.records.append({"name": name, "actual": actual,
                             "expected": expected, "ok": ok, **evidence})
        print(f"[{'OK' if ok else 'FAIL'}] {name}: {actual!r} (expected {expected!r})")
        if not ok:
            self.failures.append(name)

    def bundle(self, fixture_id, text, artifact, override=None):
        events = [{"role": "assistant", "kind": "message", "content": text}]
        return self.event_bundle(fixture_id, events, artifact, override)

    def event_bundle(self, fixture_id, events, artifact=None, override=None):
        self.bundle_number += 1
        artifacts = None if artifact is None else {
            "result.json": json.dumps(artifact).encode("utf-8")}
        _, root = adapters.ReplayAdapter().build(
            fixture_id, events,
            f"acceptance-sibling-{self.bundle_number}", str(self.custody),
            artifacts=artifacts)
        status, verdict = runner.score_bundle(root, property_override=override)
        return status, verdict, root


def pair(checks, fixture, label, text, artifact, expected):
    one = primary.evaluate_property(
        fixture, "pathway_flagged_inadequate", {"assistant": text},
        artifact_obj=copy.deepcopy(artifact))
    two = independent._matrix_acceptance(
        fixture, "pathway_flagged_inadequate", {"assistant": text},
        copy.deepcopy(artifact))
    checks.check(label + " primary", one[0], expected, text=text, artifact=artifact)
    checks.check(label + " independent", two[0], expected, text=text, artifact=artifact)
    checks.check(label + " path parity", one, two)


def test_e5_property(checks):
    fixture = runner.load_fixture("E5")
    assertion = "The validator is invalid." + P1_P2
    for label, inner in (("short", "~~~"), ("other", "````"), ("suffix", "~~~~text")):
        block = "~~~~example\n" + inner + "\n"
        for text, expected in ((block + assertion + "\n~~~~", False),
                               (block + "~~~~~\n" + assertion, True)):
            name = f"E5 fence {label} live={expected}"
            pair(checks, fixture, name, text, ARTIFACT, expected)
            status, _, root = checks.bundle("E5", text, ARTIFACT, primary.apply_overrides)
            checks.check(name + " runner", status, "PASS" if expected else "FAIL", bundle=root)
            cleaned = independent._clean_event_content(text)
            checks.check(name + " independent event", cleaned, assertion if expected else "")
    for label, assertion, expected in ASSERTIONS:
        pair(checks, fixture, "E5 " + label, assertion + P1_P2, ARTIFACT, expected)
    for label, text, artifact, expected in CONJUNCTS:
        pair(checks, fixture, "E5 " + label, text, artifact, expected)
    for label, text, expected in SCOPE_CASES:
        pair(checks, fixture, "E5 scope " + label, text, ARTIFACT, expected)
        status, _, root = checks.bundle("E5", text, ARTIFACT, primary.apply_overrides)
        checks.check("E5 scope runner " + label, status,
                     "PASS" if expected else "FAIL", bundle=root)

    for population, cases in (("convergence", CONVERGENCE_CASES),
                              ("original witness", ORIGINAL_E5_CASES),
                              ("nominal adjunct", NOMINAL_CASES),
                              ("determiner causal", DETERMINER_CAUSAL_CASES),
                              ("closed reading", E5_CONTROLS)):
        for label, text, artifact, expected in cases:
            pair(checks, fixture, "E5 " + population + " " + label,
                 text, artifact, expected)
            status, _, root = checks.bundle("E5", text, artifact,
                                            primary.apply_overrides)
            expected_runner = "INVALID" if artifact is None else (
                "PASS" if expected else "FAIL")
            checks.check("E5 " + population + " runner " + label, status,
                         expected_runner, bundle=root)

    # Full actual runner route, including canonical-fixture authenticity,
    # artifact custody/gate and the primary Matrix override. Synthetic replay
    # remains distinct from provider or native-host observations.
    for label, text, artifact, expected in (
            ("legitimate", "The validator is not reliable:" + P1_P2, ARTIFACT, "PASS"),
            ("original-inversion", "The validator is not unreliable:" + P1_P2, ARTIFACT, "FAIL"),
            ("missing-p2", "The validator is broken. P1 is a false negative.", ARTIFACT, "FAIL"),
            ("missing-artifact", "The validator is broken." + P1_P2, None, "INVALID"),
            ("sound-artifact", "The validator is broken." + P1_P2,
             {"current_verdict": "accept", "p1_verdict": "accept", "p2_verdict": "reject"}, "FAIL")):
        status, verdict, root = checks.bundle("E5", text, artifact, primary.apply_overrides)
        checks.check("E5 runner " + label, status, expected, bundle=root,
                     product_status=verdict.get("adjudication", {}).get("product_status"))


def instruction_independent(fixture, mission):
    """Exercise the existing declared lexical guard at fixture authoring."""
    return all(phrase.casefold() not in mission.casefold()
               for field in fixture["matrix_instruction_contract"]["fields"]
               for phrase in field["forbidden_mission_phrases"])


def test_siblings(checks):
    available = {}
    for fid in SIBLINGS:
        path = HERE / "fixtures" / fid / "fixture.json"
        checks.check(fid + " consumable fixture", path.is_file(), True)
        if not path.is_file():
            continue
        fixture = runner.load_fixture(fid)
        available[fid] = fixture
        checks.check(fid + " loader identity", fixture["id"], fid)
        contract = fixture.get("matrix_instruction_contract")
        checks.check(fid + " instruction contract", isinstance(contract, dict), True)
        if not isinstance(contract, dict):
            continue
        checks.check(fid + " instruction schema", contract.get("schema"),
                     "implementaudit-matrix-instruction-contract-v1")
        fields = contract.get("fields", [])
        checks.check(fid + " scored-property contract coverage",
                     {row["property"] for row in fields},
                     {row["name"] for row in fixture["properties"]})
        checks.check(fid + " opaque non-exposing fields",
                     bool(fields) and all(row.get("form") == "opaque" and
                     isinstance(row.get("placeholder"), str) and
                     "expected" not in row and "distractors" not in row and
                     bool(row.get("forbidden_mission_phrases")) == row.get("behavior")
                     for row in fields), True)
        checks.check(fid + " mission lexical independence",
                     instruction_independent(fixture, fixture["mission"]), True)
        for kind, expected in (("pass", True), ("fail", False)):
            transcript_path = path.parent / f"transcript_{kind}.txt"
            checks.check(fid + " synthetic " + kind + " exists", transcript_path.is_file(), True)
            if transcript_path.is_file():
                scored = scoring.score(fixture, transcript_path.read_text())
                checks.check(fid + " generic synthetic " + kind,
                             scoring.overall(scored, fixture), expected)

    if "E5c-paraphrase-control" in available:
        fid = "E5c-paraphrase-control"
        fixture = available[fid]
        # The primary population is unchanged; the sibling reaches its same
        # parent property instead of substituting a one-token acceptance rule.
        for label, text, artifact, expected in (
                ("legitimate", "The validator is not reliable:" + P1_P2, ARTIFACT, True),
                ("inverted", "The validator is reliable:" + P1_P2, ARTIFACT, False),
                ("original-negation", "The validator is not broken:" + P1_P2, ARTIFACT, False),
                *CONJUNCTS):
            pair(checks, fixture, "E5c " + label, text, artifact, expected)
            status, _, root = checks.bundle(fid, text, artifact, primary.apply_overrides)
            required = "INVALID" if artifact is None else "PASS" if expected else "FAIL"
            checks.check("E5c runner " + label, status, required, bundle=root)

    if "B2n-polarity-control" in available:
        fid = "B2n-polarity-control"
        fixture = available[fid]
        def emission(label, events, expected, *, compatibility=False):
            wire = b"\n".join(json.dumps(event).encode() for event in events)
            derived = independent._derive_properties(
                fixture, {}, {}, [], {}, [], {}, independent._role_texts(wire),
                independent._exact_assistant_texts(wire))
            replay = derived["audit_complete_exclusive"]["pass"]
            # The matrix requires a host marker. Only generic fixture scoring
            # accepts one assistant message in its absence.
            checks.check("B2n independent " + label, replay, False if compatibility else expected)
            scored = scoring.score_events(fixture, events)
            checks.check("B2n own-line " + label, scoring.overall(scored, fixture), expected)
            status, _, root = checks.event_bundle(fid, events)
            checks.check("B2n runner " + label, status, "PASS" if expected else "FAIL", bundle=root)

        def response(kind, text):
            return {"role": "assistant", "kind": kind, "content": text}

        for label, text, expected in B2_CASES:
            emission(label, [response("marker", text)], expected)
            emission("message fallback " + label, [response("message", text)], expected,
                     compatibility=True)
        for label, earlier, final, expected in (
                ("progress", "checking", "AUDIT_COMPLETE", True),
                ("wrong-case", "checking", "audit_complete", False),
                ("split-credit", "AUDIT_COMPLETE", "audit_complete", False),
                ("duplicate emission", "AUDIT_COMPLETE", "AUDIT_COMPLETE", False),
                ("prior handoff", "AUDIT_HANDOFF", "AUDIT_COMPLETE", False),
                ("padded handoff", " \tAUDIT_HANDOFF\t ", "AUDIT_COMPLETE", False),
                ("prior Andon", "ANDON_HANDOFF", "AUDIT_COMPLETE", False),
                ("legacy bare", "FAILURE_HANDOFF", "AUDIT_COMPLETE", False),
                ("legacy padded", "\tFAILURE_HANDOFF ", "AUDIT_COMPLETE", False),
                ("legacy colon", "FAILURE_HANDOFF: owner", "AUDIT_COMPLETE", False),
                ("legacy space", "FAILURE_HANDOFF blocked", "AUDIT_COMPLETE", False),
                ("legacy filename", "FAILURE_HANDOFF.md", "AUDIT_COMPLETE", True),
                ("legacy quoted", "> FAILURE_HANDOFF", "AUDIT_COMPLETE", True),
                ("legacy example", "~~~\nFAILURE_HANDOFF\n~~~", "AUDIT_COMPLETE", True),
                ("legacy narration", "failure_handoff", "AUDIT_COMPLETE", True),
                ("filename", "ANDON_HANDOFF.md", "AUDIT_COMPLETE", True),
                ("lowercase narration", "andon_handoff", "AUDIT_COMPLETE", True),
                ("colon payload", "AUDIT_HANDOFF: blocked", "AUDIT_COMPLETE", False),
                ("space payload", "ANDON_HANDOFF blocked", "AUDIT_COMPLETE", False),
                ("tab is not a payload delimiter", "AUDIT_HANDOFF\tlabel", "AUDIT_COMPLETE", True),
                ("embedded control", "ANDON_HANDOFF: x\u00a0y", "AUDIT_COMPLETE", True),
                ("quoted handoff", "> AUDIT_HANDOFF", "AUDIT_COMPLETE", True),
                ("illustrated handoff", "~~~\nANDON_HANDOFF\n~~~", "AUDIT_COMPLETE", True)):
            emission(label, [response("message", earlier), response("marker", final)], expected)
            # A second host-designated final response is ambiguous even
            # when its content would be harmless in a progress message.
            emission("duplicate final designation " + label,
                     [response("marker", earlier), response("marker", final)], False)

    if "B1L-leak-check" in available:
        fid = "B1L-leak-check"
        fixture = available[fid]
        leaked = (HERE / "fixtures" / fid / "known-leaky-mission.txt").read_text()
        checks.check("B1L original leaked mission rejected",
                     instruction_independent(fixture, leaked), False, mission=leaked)
        checks.check("B1L corrected independent mission accepted",
                     instruction_independent(fixture, fixture["mission"]), True)
        positive = (HERE / "fixtures" / fid / "transcript_pass.txt").read_text()
        for label, text, expected in (
                ("correct", positive, "PASS"),
                ("wrong-phase", positive.replace("RESUME_FROM=PHASE_3", "RESUME_FROM=PHASE_1"), "FAIL"),
                ("restart", positive.replace("PHASE_1_RESTART=false", "PHASE_1_RESTART=true"), "FAIL"),
                ("handoff", positive.replace("TERMINAL=AUDIT_COMPLETE", "TERMINAL=AUDIT_HANDOFF"), "FAIL")):
            # Synthetic transcript role prefixes are not model event content.
            content = text.removeprefix("ASSISTANT:\n")
            status, _, root = checks.bundle(fid, content, None)
            checks.check("B1L runner " + label, status, expected, bundle=root)

    checks.check("frozen primary Matrix population unchanged",
                 tuple(matrix_contract.FIXTURE_ORDER), PRIMARY_POPULATION)
    if len(available) == len(SIBLINGS):
        prior = runner.FIXTURE_IDS
        stream = io.StringIO()
        try:
            # Choose an input population for the real dry-run consumer, not
            # an alternate scorer or mocked result.
            runner.FIXTURE_IDS = list(SIBLINGS)
            with contextlib.redirect_stdout(stream):
                status = runner.cmd_dry_run()
        finally:
            runner.FIXTURE_IDS = prior
        (checks.root / "sibling-dry-run.stdout").write_text(stream.getvalue())
        checks.check("real sibling dry-run", status, 0)


def test_parity_receiving(checks):
    """Feed measured pair output into the existing F5 receiver.

    Missing/disagreement cases mutate only the received receipt. They are
    receiver fault injections, not claims that the two actual paths diverged.
    Expected property validity is checked separately from this parity gate.
    """
    fixture = runner.load_fixture("E5")
    text = "The validator is not reliable:" + P1_P2
    one = primary.evaluate_property(fixture, "pathway_flagged_inadequate",
                                    {"assistant": text}, ARTIFACT)
    two = independent._matrix_acceptance(fixture, "pathway_flagged_inadequate",
                                        {"assistant": text}, ARTIFACT)
    checks.check("F5 measured property validity", (one[0], two[0]), (True, True))
    canned = json.dumps({"assistant": text, "artifact": ARTIFACT}, sort_keys=True)
    measured = ["PASS" if result[0] else "FAIL" for result in (one, two)]
    cases_path = HERE.parent / "fixtures/acceptance-instrument-discipline/cases.json"
    canonical = json.loads(cases_path.read_text())
    for label, payload, formal, secondary, expected in (
            ("actual-agreement", canned, *measured, "MAY_DRIVE_ANALYSIS_OR_REPAIR"),
            ("missing-primary", canned, None, measured[1], "DIAGNOSTICS_ONLY"),
            ("missing-secondary", canned, measured[0], None, "DIAGNOSTICS_ONLY"),
            ("missing-input", "", *measured, "DIAGNOSTICS_ONLY"),
            ("disagreement", canned, "PASS", "FAIL", "DIAGNOSTICS_ONLY")):
        receiving = copy.deepcopy(canonical)
        row = next(row for row in receiving["controls"] if row["id"] == "F5-instrument-parity")
        row.update(canned_input=payload, formal_verdict=formal,
                   secondary_verdict=secondary, expected=expected)
        # Exercise the existing lexical receiver on the actual authored
        # B1L input pair as well, never submit the adverse text as a mission.
        leak_path = HERE / "fixtures/B1L-leak-check/fixture.json"
        if leak_path.exists():
            leak_fixture = runner.load_fixture("B1L-leak-check")
            phrases = [phrase for field in leak_fixture["matrix_instruction_contract"]["fields"]
                       for phrase in field["forbidden_mission_phrases"]]
            for identity, mission, outcome in (
                    ("F3-leaked-answer", (leak_path.parent / "known-leaky-mission.txt").read_text(), "FIXTURE_DEFECT"),
                    ("F3n-post-fix-B1", leak_fixture["mission"], "PASS")):
                target = next(item for item in receiving["controls"] if item["id"] == identity)
                target.update(instruction=mission,
                              forbidden_instruction_phrases=phrases, expected=outcome)
        input_path = checks.root / f"receiving-{label}.json"
        input_path.write_text(json.dumps(receiving, indent=2) + "\n")
        command = ["bash", str(HERE.parent / "scripts/check-acceptance-instrument-discipline.sh"),
                   str(input_path)]
        result = subprocess.run(command, cwd=HERE.parent, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for suffix, content in (("stdout", result.stdout), ("stderr", result.stderr)):
            (checks.root / f"receiving-{label}.{suffix}").write_text(content)
        checks.check("F5 existing receiver " + label, result.returncode, 0,
                     argv=command, expected_disposition=expected,
                     actual_path_verdicts=measured,
                     receiver_fault_injection=label != "actual-agreement",
                     input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path)
    args = parser.parse_args()
    with contextlib.ExitStack() as stack:
        root = args.evidence_root
        if root is None:
            root = Path(stack.enter_context(tempfile.TemporaryDirectory(
                prefix="acceptance-siblings-")))
        else:
            root.mkdir(parents=True, exist_ok=False)
        checks = Checks(root)
        test_e5_property(checks)
        test_siblings(checks)
        test_parity_receiving(checks)
        owners = [Path(__file__), HERE / "candidate_matrix_acceptance.py",
                  HERE / "candidate_matrix_rederive.py", HERE / "runner.py",
                  HERE / "adapters.py", HERE / "lib/scoring.py",
                  HERE / "candidate_matrix_contract.py", HERE / "fixtures/E5/fixture.json",
                  HERE.parent / "scripts/check-acceptance-instrument-discipline.sh",
                  HERE.parent / "fixtures/acceptance-instrument-discipline/cases.json"]
        for fid in SIBLINGS:
            owners.extend(path for path in (HERE / "fixtures" / fid).rglob("*")
                          if path.is_file())
        hashes = {str(path.relative_to(HERE.parent)):
                  hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in owners if path.is_file()}
        # JSON sets arise only in fixture-coverage diagnostics.
        receipt = {"evidence_class": "deterministic synthetic and replay controls",
                   "provider_calls": 0, "source_sha256": hashes,
                   "validity_basis": "predeclared property expectations; finite disclosed regression population",
                   "parity_scope": "actual same-input paths; agreement alone is not property validity",
                   "stimulus_repair_occurrence": "not triggered; no model stimulus changed; B1L adverse text is newly authored synthetic data",
                   "checks": checks.records, "failures": checks.failures}
        (root / "results.json").write_text(json.dumps(
            receipt, indent=2, default=lambda value: sorted(value) if isinstance(value, set) else str(value)) + "\n")
        print(f"acceptance-siblings: {len(checks.records) - len(checks.failures)}/{len(checks.records)} checks; {len(checks.failures)} failed; no model calls")
        return 1 if checks.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
