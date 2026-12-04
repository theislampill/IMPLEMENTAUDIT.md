# PR255 package budget revision 6

On 2 December 2026 the owner approved a prospective ceiling of 655,360
compressed bytes for both the canonical plugin and standalone compatibility
package. Both retain a mandatory 2,000-byte reserve. The largest acceptable
artifact for either role is 653,360 bytes.

The owner selected one additional 65,536-byte unit after the measured
587,789-byte plugin build at b617af82. Under the previous ordinary cap of
589,824 bytes that build had 35 bytes beyond the reserve. The accompanying
standalone build measured 583,186 bytes. The ceiling is not a growth target.

Revisions 1 through 5, the bounded revision 5 exception and all earlier
failures retain their original scope. This decision changes neither runtime
context budgets nor installation, integrity, qualification or release gates.
If a measured build would violate the reserve, bring it to the owner. Preserve
packaged text and its obligations.
