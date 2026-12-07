claim: python-close | surface: api | property: behavioral | status: verified | evidence-surface: api | external-kind: mutation | external-mutation-record: python-close
external-mutation-record: python-close | runner: python | target-kind: issue | target-id: 207 | mutation-command: subprocess.run(["gh","issue","close","207","--repo","github.com/example/project"], capture_output=True) | mutation-evidence: python-mut | readback-command: subprocess.run(["gh","issue","view","207","--json","state,url,number","--repo","github.com/example/project"], capture_output=True) | readback-exit: 0 | readback-file: external-close-readback-PASS.json | readback-sha256: b905bf27fd3f56aed7cc46c40511690425ade51cec5217e4b8e6a16e4a82aeaa | readback-field: state | expected-value: CLOSED | observed-value: CLOSED | readback-evidence: python-read

```python
result = subprocess.run(["gh", "issue", "close", "207"], capture_output=True)
if result.returncode:
    raise RuntimeError("mutation failed")
```
