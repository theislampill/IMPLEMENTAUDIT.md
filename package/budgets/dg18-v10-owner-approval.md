# DG18 package budget revision 10

The sole Astra principal applies the prospective capacity decision for
runtime 0.4.1 and release family v0.4.1.0. The complete owner direction
has SHA-256
`11fbf80719b52d9e8b59a348bd922404c08874758f65de1882881298cccbae8a`.
Revision 10 supersedes revision 9 for this line. Preserve all earlier
budgets, approvals and failures.

The first corrected revision 9 projection had binary patch SHA-256
`9a066312f25d878f6ff54a18a69cd2e2058523057c34d3dec8aa1c35488f8952`.
The contractual Zopfli build refused the standalone archive. Its
1,064 bytes of headroom fell 936 bytes short of the mandatory reserve.
Separate verification accepted the plugin and confirmed the standalone
refusal. Independent accounting verified the member sets, payloads,
modes, CRCs, source identities, compression and framing.

| Role | Members | Compressed bytes | Framing | Total | Prior usable | Margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Canonical plugin | 76 | 776,890 | 13,106 | 789,996 | 849,968 | 59,972 spare |
| Standalone compatibility | 73 | 775,546 | 9,822 | 785,368 | 784,432 | 936 over |

The largest compressed member increases over the preceding projection
in both roles were run-root decisions and supervision (850 bytes),
phase structure and projection (662), closure validation (547), lesson
records (400), authorization handling (179), evidence receipts (28)
and packet reading (10). The generated inventories grew by 2 bytes in
the plugin and 13 in standalone.

For each role round its measured total plus 2,000 up to whole units of
65,536 bytes. The plugin requires 789,996 + 2,000 = 791,996 bytes.
Standalone requires 785,368 + 2,000 = 787,368 bytes. Both exceed twelve
units (786,432) and fit thirteen (851,968). Keep the plugin cap at
851,968 and raise standalone to 851,968. Each role has 849,968 usable
bytes and a mandatory reserve of 2,000.

This decision fixes both caps once. Rebuild and verify the complete
archives separately at these limits. Keep the historical builder
selections and refusal controls. Capacity approval grants no final fit,
release, installation, provider admission or native execution credit.
