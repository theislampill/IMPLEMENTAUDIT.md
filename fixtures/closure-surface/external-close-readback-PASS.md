claim: close-207 | surface: api | property: behavioral | status: verified | evidence-surface: api | external-kind: mutation | external-mutation-record: close-207 | external-authorization-grant: grant-close-207
external-mutation-record: close-207 | runner: bash | target-kind: issue | target-id: 207 | mutation-command: gh issue close 207 --repo github.com/example/project | mutation-exit: 0 | mutation-evidence: mut-207 | readback-command: gh issue view 207 --json state,url,number --repo github.com/example/project | readback-exit: 0 | readback-file: external-close-readback-PASS.json | readback-sha256: b905bf27fd3f56aed7cc46c40511690425ade51cec5217e4b8e6a16e4a82aeaa | readback-field: state | expected-value: CLOSED | observed-value: CLOSED | readback-evidence: read-207
external-authorization-grant: grant-close-207 | record-file: external-close-authorization.txt | record-sha256: e6569ac21ad12cc77564c5621a6d75a8eabcdf0f744ff9883a165a3525ccdd89

## Suggested Commit Message When No Commit Authorized

```text
fix: issue 207 closure verified

Evidence anchor: claim:close-207
```
