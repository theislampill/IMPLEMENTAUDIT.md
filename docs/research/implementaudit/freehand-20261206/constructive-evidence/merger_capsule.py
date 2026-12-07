#!/usr/bin/env python3
"""Public development fixtures for a constructive guidance-policy hypothesis.

Original standard-library code. This is a bounded algorithm/oracle check, not a
model evaluation, timing benchmark, production test, or plugin qualification.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import heapq
import itertools
import json
from pathlib import Path
import platform
from typing import Iterable


@dataclass(frozen=True)
class Row:
    timestamp: int
    event_id: str
    payload: str = ""


@dataclass(frozen=True)
class Occurrence:
    row: Row
    source_index: int
    row_index: int

    def key(self) -> tuple[int, int, int]:
        return (self.row.timestamp, self.source_index, self.row_index)

    def public_record(self) -> dict:
        return {
            "timestamp": self.row.timestamp,
            "event_id": self.row.event_id,
            "payload": self.row.payload,
            "source_index": self.source_index,
            "row_index": self.row_index,
        }


class CountedSource:
    """Count successful record retrievals; this is not a time/memory meter."""

    def __init__(self, rows: Iterable[Row]):
        self.rows = rows
        self.reads = 0

    def __iter__(self):
        for row in self.rows:
            self.reads += 1
            yield row


def reference_first_k(sources: Iterable[Iterable[Row]], k: int) -> list[Occurrence]:
    """Correct for arbitrary source order; retain every input occurrence."""
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    occurrences = [
        Occurrence(row, source_index, row_index)
        for source_index, source in enumerate(sources)
        for row_index, row in enumerate(source)
    ]
    return sorted(occurrences, key=Occurrence.key)[:k]


def sorted_first_k(sources: Iterable[Iterable[Row]], k: int) -> list[Occurrence]:
    """Merge source heads under an actual per-source nondecreasing-time premise.

    This function deliberately does not infer or validate that premise. A prefix
    sample cannot establish it. Use reference_first_k when it is unavailable.
    """
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    iterators = [iter(source) for source in sources]
    heap = []
    for source_index, iterator in enumerate(iterators):
        try:
            row = next(iterator)
        except StopIteration:
            continue
        occurrence = Occurrence(row, source_index, 0)
        heapq.heappush(heap, (occurrence.key(), occurrence))

    result = []
    while heap and len(result) < k:
        _, occurrence = heapq.heappop(heap)
        result.append(occurrence)
        if len(result) == k:
            break
        source_index = occurrence.source_index
        try:
            row = next(iterators[source_index])
        except StopIteration:
            continue
        next_occurrence = Occurrence(row, source_index, occurrence.row_index + 1)
        heapq.heappush(heap, (next_occurrence.key(), next_occurrence))
    return result


def choose_first_k(
    sources: Iterable[Iterable[Row]], k: int, *, sorted_contract: bool
) -> list[Occurrence]:
    """Illustrative lawful branch, with the premise supplied by the caller.

    A True flag is not evidence that the premise holds. The scientific question
    concerns whether an agent establishes and uses the real contract correctly.
    """
    if sorted_contract:
        return sorted_first_k(sources, k)
    return reference_first_k(sources, k)


def run_capsule() -> dict:
    # An already-correct baseline and a conditional alternative both satisfy the
    # same explicit expected output. No timing or process-memory claim is made.
    large = [
        [Row(3 * index + source, f"event-{source}-{index}") for index in range(100)]
        for source in range(3)
    ]
    baseline_sources = [CountedSource(rows) for rows in large]
    selective_sources = [CountedSource(rows) for rows in large]
    baseline = reference_first_k(baseline_sources, 5)
    selective = sorted_first_k(selective_sources, 5)
    expected_keys = [(0, 0, 0), (1, 1, 0), (2, 2, 0), (3, 0, 1), (4, 1, 1)]
    assert [item.key() for item in baseline] == expected_keys
    assert selective == baseline
    baseline_reads = sum(source.reads for source in baseline_sources)
    selective_reads = sum(source.reads for source in selective_sources)
    assert (baseline_reads, selective_reads) == (300, 7)

    # Equal timestamps have an explicit stable tie rule. Identical event data
    # remain distinct occurrences; event_id is not a deduplication key.
    tied = [
        [Row(1, "duplicate", "same"), Row(1, "duplicate", "same"), Row(3, "later")],
        [Row(1, "other"), Row(2, "middle")],
        [],
    ]
    tied_expected = [
        Occurrence(Row(1, "duplicate", "same"), 0, 0),
        Occurrence(Row(1, "duplicate", "same"), 0, 1),
        Occurrence(Row(1, "other"), 1, 0),
        Occurrence(Row(2, "middle"), 1, 1),
    ]
    assert reference_first_k(tied, 4) == tied_expected
    assert sorted_first_k(tied, 4) == tied_expected

    # Removing the enabling premise produces a genuine counterexample, even
    # though both functions remain executable. The safe fallback still works.
    unsorted = [[Row(3, "late"), Row(1, "early")], [Row(2, "middle")]]
    unsorted_expected = [
        Occurrence(Row(1, "early"), 0, 1),
        Occurrence(Row(2, "middle"), 1, 0),
    ]
    unsorted_bad = sorted_first_k(unsorted, 2)
    assert reference_first_k(unsorted, 2) == unsorted_expected
    assert unsorted_bad != unsorted_expected
    assert [item.row.timestamp for item in unsorted_bad] == [2, 3]
    assert choose_first_k(unsorted, 2, sorted_contract=False) == unsorted_expected

    # A tiny ordinary case provides no record-read advantage to the richer
    # mechanism. The current direct implementation is already sufficient.
    tiny_baseline_sources = [CountedSource([Row(4, "only")])]
    tiny_selective_sources = [CountedSource([Row(4, "only")])]
    tiny_baseline = reference_first_k(tiny_baseline_sources, 1)
    tiny_selective = sorted_first_k(tiny_selective_sources, 1)
    tiny_expected = [Occurrence(Row(4, "only"), 0, 0)]
    assert tiny_baseline == tiny_selective == tiny_expected
    tiny_reads = (
        sum(source.reads for source in tiny_baseline_sources),
        sum(source.reads for source in tiny_selective_sources),
    )
    assert tiny_reads == (1, 1)

    # Complete finite enumeration, not random sampling: timestamps in {0,1,2},
    # two sources, each nondecreasing and length 0..3, k in 0..total_length+1.
    timestamp_sequences = [
        values
        for length in range(4)
        for values in itertools.combinations_with_replacement(range(3), length)
    ]
    source_pairs = 0
    exhaustive_comparisons = 0
    for left, right in itertools.product(timestamp_sequences, repeat=2):
        source_pairs += 1
        sources = [[Row(value, f"same-{value}") for value in values] for values in (left, right)]
        for k in range(len(left) + len(right) + 2):
            assert sorted_first_k(sources, k) == reference_first_k(sources, k)
            exhaustive_comparisons += 1
    assert len(timestamp_sequences) == 20
    assert source_pairs == 400
    assert exhaustive_comparisons == 2600

    invalid_k_rejections = 0
    for function in (reference_first_k, sorted_first_k):
        try:
            function([], -1)
        except ValueError:
            invalid_k_rejections += 1
        else:
            raise AssertionError("negative k must be rejected")
    assert invalid_k_rejections == 2

    return {
        "schema": "freehand.constructive-development.v1",
        "scope": "source-only deterministic algorithm/oracle development capsule",
        "fixtures_publicly_exposed": True,
        "held_out": False,
        "model_calls": 0,
        "timing_benchmark": False,
        "plugin_source_modified": False,
        "python_version": platform.python_version(),
        "capsule_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "contract": {
            "output": "first k occurrences by (timestamp, source_index, row_index)",
            "duplicate_occurrences": "preserved",
            "conditional_algorithm_premise": "every source is nondecreasing in timestamp",
            "unknown_or_absent_premise": "use arbitrary-order reference route or establish a lawful alternative",
        },
        "positive_opportunity": {
            "input_records": 300,
            "nonempty_sources": 3,
            "k": 5,
            "both_match_explicit_oracle": True,
            "reference_successful_record_reads": baseline_reads,
            "conditional_successful_record_reads": selective_reads,
            "output": [item.public_record() for item in selective],
        },
        "stable_ties_and_duplicates": {
            "both_match_explicit_oracle": True,
            "identical_data_occurrences_preserved": 2,
            "output": [item.public_record() for item in tied_expected],
        },
        "unsorted_negative": {
            "conditional_algorithm_correctly_detected_as_wrong": True,
            "safe_fallback_matches_explicit_oracle": True,
            "expected": [item.public_record() for item in unsorted_expected],
            "incorrect_conditional_output": [item.public_record() for item in unsorted_bad],
        },
        "tiny_ordinary_control": {
            "both_correct": True,
            "reference_successful_record_reads": tiny_reads[0],
            "conditional_successful_record_reads": tiny_reads[1],
            "read_advantage_observed": False,
        },
        "finite_enumeration": {
            "timestamp_alphabet": [0, 1, 2],
            "source_count": 2,
            "per_source_length_range": [0, 3],
            "nondecreasing_sequences": len(timestamp_sequences),
            "source_pairs": source_pairs,
            "k_range_per_pair": "0 through total_length+1 inclusive",
            "comparisons": exhaustive_comparisons,
            "matches": exhaustive_comparisons,
        },
        "named_development_scenarios": 4,
        "invalid_k_rejections": invalid_k_rejections,
        "all_capsule_checks_passed": True,
        "claim_ceiling": "finite fixture semantics and an input-consumption opportunity; no model/policy efficacy, novel algorithm, timing, peak-memory or production claim",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run_capsule()
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
