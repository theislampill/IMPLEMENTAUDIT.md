# DG18 package budget revision 9

The sole Astra principal applies the owner's prospective capacity decision
for the 0.4.1 runtime and v0.4.1.0 release line under SHA-256
`2aaf023d749bc3c64fe68937293a440dc967879224bfd0a0afc3717cb2d15cba`.
This supersedes revision 8 for this line. The earlier approval, budgets
and refusal remain historical evidence. The decision fixes both roles
once. Later measurements cannot change either cap.

The complete revision 8 projection had binary patch SHA-256
`2c815d3096592bc0a22eedc127368c1597dee5659fe08b2b5d43cd735bce7db1`.
The contractual Zopfli build refused the plugin because its 1,207 bytes
of headroom fell below the 2,000-byte reserve. Separate verification
confirmed the plugin refusal and accepted the standalone archive.
Independent ZIP accounting checked membership, payload, modes, CRCs,
source identity and framing for each role.

| Role | Members | Compressed bytes | Framing | Total | Margin against 784,432 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Canonical plugin | 76 | 772,119 | 13,106 | 785,225 | 793 over |
| Standalone compatibility | 73 | 770,756 | 9,822 | 780,578 | 3,854 spare |

The largest compressed member increases over the preceding projection
were lesson decisions and stream handling (387 bytes), record validation
and recurrence (333), authorization range validation (98), provenance
matching (44), successor and precedence checks (33) and phase observation
(18). These decisions preserve original bytes at the applicable checks.

Round each measured size plus the required 2,000 bytes up to a multiple
of 65,536. The plugin requires 785,225 + 2,000 = 787,225 bytes, or 13
units. Its cap is 851,968 bytes with 849,968 usable. Standalone requires
780,578 + 2,000 = 782,578 bytes, or 12 units. Its cap remains 786,432
bytes with 784,432 usable. Both roles retain the full reserve.

Verify both rebuilt archives and the exact source separately. Preserve
the previous builder selections and test controls. Capacity approval
grants no release, installation, provider admission, native execution
or claim of final fit.
