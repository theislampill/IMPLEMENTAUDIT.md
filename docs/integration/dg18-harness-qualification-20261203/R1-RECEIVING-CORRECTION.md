# R1 constructed receiving correction — pending final review

The original immutable source packet is retained at patch SHA-256
`76d6a5f248be9fe725398c4e6a81a1c31b80f9d58a4ad3fabb80839fc6fe38b7`.
Its independent cold reader found missing selected-prior positive and
wrong-original/later-correct interpretive facts, with no projection loss.
The added regression failed in three subcases on that population.

The revised patch is `d77be9a3a90bd51db21044598414f96ae820301da505ebcd8b808724d7568dff`.
Only `occurrence_preservation_test.py` changes from the earlier twelve-file
engineering packet. It selects the retained prior, adds exact constructed
response preimages and a protected owner-bound disposition, and adds two
semantic faults. Three focused controls passed; the full occurrence suite
ran eleven cases with nine passes and two optional documentary skips.
A new independent blind account and comparison are in progress. These
controls introduce no runtime schema or native authority.
