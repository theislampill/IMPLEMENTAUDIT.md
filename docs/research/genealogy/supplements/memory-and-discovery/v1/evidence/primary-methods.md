# Selective primary methods: why expressive power is not the whole question

These selective checks address whether an improved representation can help when the original language already expresses a solution. They do not repeat the three supplied-paper investigation or commission implementation of the cited systems. Source access was on 6 December 2026; no external experiment was rerun.

## DreamCoder

The examined subject was the 16-page [PLDI 2021 paper](https://people.csail.mit.edu/asolar/papers/EllisWNSMHCST21.pdf), [DOI 10.1145/3453483.3454080](https://doi.org/10.1145/3453483.3454080), especially the introduction/Figure 1 and §§5.1–5.2. It learns reusable functions from solved programs together with a search policy. Its learned programs can be expanded into initial primitives, yet representation and search learning contribute to held-out solving. The comparison includes missing-library, missing-recognition and whole-solution-memorization alternatives. This motivates reusable decomposition rather than only retained final answers. Typed languages, learned neural guidance, defined task populations and substantial search resources differ materially from a pretrained engineering agent. It supplies no measured effect of adding a natural-language instruction to IMPLEMENTAUDIT.

## Stitch

The examined subject was the [POPL 2023 paper](https://mlb2251.github.io/stitch.pdf), [DOI 10.1145/3571234](https://doi.org/10.1145/3571234), especially the introduction/Figure 1, search/compression objective and §6.2. Stitch derives parameterized abstractions from existing programs, which need not be failed solutions. Its evaluation includes held-out program compression and abstraction-search cost comparisons where tractable. Compressivity and library-search resources are not observed success by later engineering agents. The relevant question is whether a learned relation helps a receiving task after counting its derivation, selection, validation and maintenance burden.

## Consequence for a bounded engineering comparison

Neither an already general language nor an already adequate solution rules out a better decomposition or search representation. Conversely, neither paper shows that the current native route fails to find the same relation. The [native-motivated representation derivation](representation-assay/DERIVATION.md) supplies a more direct constructive source and explicit negative control. The task outcome and real costs, rather than program length or new terminology, must decide any stronger application claim.
