claim: bash-close | surface: api | property: behavioral | status: verified | evidence-surface: api | external-kind: mutation | external-mutation-record: bash-close
external-mutation-record: bash-close | runner: bash | target-kind: issue | target-id: 207 | mutation-command: gh issue close 207 --repo github.com/example/project | mutation-evidence: bash-mut | readback-command: gh issue view 207 --json state,url,number --repo github.com/example/project | readback-exit: 0 | readback-file: external-close-readback-PASS.json | readback-sha256: b905bf27fd3f56aed7cc46c40511690425ade51cec5217e4b8e6a16e4a82aeaa | readback-field: state | expected-value: CLOSED | observed-value: CLOSED | readback-evidence: bash-read

```bash
true
unrelated_rc=$?
```
