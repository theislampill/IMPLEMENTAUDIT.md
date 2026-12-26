# DG18 package budget revision 11

The complete capacity direction has SHA-256
`bdaee2416e23f9456e20256bceeeaf95c57c35440734540ea3e2427002f6cd37`.
Revision 11 supersedes revision 10 for runtime 0.4.1 and family v0.4.1.0.
Retain all earlier budgets, approvals, measurements and refusals.

The revision 10 projection used commit efd68ac8ac4dd5c45a31759bf76ef3f9875f7d7b,
tree 804288e966e40626bd2862f3a3f6865149cf5465 (clean),
with binary source diff SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
The independent accounting receipt has SHA-256 0da418d857b0199a6ddc2a5c24d0e1b79909af69bfd6b38e24e37015fdd3f8b8.

| Role | Members | Compressed | Framing | Total | Prior usable | Margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| canonical_plugin | 78 | 895,864 | 13,442 | 909,306 | 849,968 | -59,338 |
| standalone_compatibility | 75 | 894,495 | 10,070 | 904,565 | 849,968 | -54,597 |

Keep 2,000 bytes reserved per role. Round upward in units of 65,536 bytes.

- canonical_plugin needs 909,306 + 2,000 = 911,306 bytes. The cap is 917,504 bytes (14 units), with 915,504 usable.
- standalone_compatibility needs 904,565 + 2,000 = 906,565 bytes. The cap is 917,504 bytes (14 units), with 915,504 usable.

Rebuild and independently verify both final archives. This decision supplies
no qualification, installation, publication or execution authority.
