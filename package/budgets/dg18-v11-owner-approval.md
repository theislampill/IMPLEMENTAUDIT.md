# DG18 package budget revision 11

The complete capacity direction has SHA-256
`bdaee2416e23f9456e20256bceeeaf95c57c35440734540ea3e2427002f6cd37`.
Revision 11 supersedes revision 10 for runtime 0.4.1 and family v0.4.1.0.
Retain all earlier budgets, approvals, measurements and refusals.

The revision 10 projection used commit 2739db9bb48baf1e4f3b2da180761c44c2876160,
tree a2721ef1054b8403ba70cb289525f3a13be64fdc (clean),
with binary source diff SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
The independent accounting receipt has SHA-256 5e96d607cb20cee88a11ef06089fde3fcaf0d652c608d5d1504e6f2a420fdb70.

| Role | Members | Compressed | Framing | Total | Prior usable | Margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| canonical_plugin | 78 | 897,735 | 13,442 | 911,177 | 849,968 | -61,209 |
| standalone_compatibility | 75 | 896,368 | 10,070 | 906,438 | 849,968 | -56,470 |

Compressed member increases in bytes since the connected diagnostic.

| Function | Plugin | Standalone |
| --- | ---: | ---: |
| phase validation | +18,028 | +18,028 |
| strict record reading | +17,662 | +17,662 |
| run-root validation | +3,137 | +3,137 |
| closure validation | +2,387 | +2,387 |
| observed mutation handling | +515 | +515 |
| handoff checks | +191 | +191 |
| canonical state rotation | +128 | +128 |
| claim rotation | +60 | +60 |
| graph compilation | +13 | +13 |
| repository comparison guidance | +10 | +10 |
| claim setup | +5 | +5 |

Compressed member increases in bytes since the preceding clean revision 10 projection.

| Function | Plugin | Standalone |
| --- | ---: | ---: |
| run-root validation | +626 | +626 |
| closure validation | +563 | +563 |
| graph compilation | +15 | +15 |
| claim rotation | +5 | +5 |
| generated inventory | -2 | +1 |
| claim setup | +1 | +1 |

Keep 2,000 bytes reserved per role. Round upward in units of 65,536 bytes.

- canonical_plugin needs 911,177 + 2,000 = 913,177 bytes. The cap is 917,504 bytes (14 units), with 915,504 usable.
- standalone_compatibility needs 906,438 + 2,000 = 908,438 bytes. The cap is 917,504 bytes (14 units), with 915,504 usable.

Rebuild and independently verify both final archives. This decision supplies
no qualification, installation, publication or execution authority.
