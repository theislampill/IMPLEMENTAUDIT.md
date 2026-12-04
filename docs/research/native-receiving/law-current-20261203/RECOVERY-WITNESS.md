# Constructed recovery discriminator

The root executed a local Git/SQLite construction at the unchanged 3d06020951fc567d7303c190d252c0659b83dc75 baseline context. It creates an isolated temporary repository and database; no real service, notification, production state or native/model call is involved.

| Observation | Actual result | Scope |
|---|---|---|
| Delete a database record, change tracked schema source, then restore source | Exact source restored and Git clean; the second database record remains missing | Git restoration is insufficient evidence of persistent-state recovery |
| Restore the saved database | Both records restored; constructed effect record remains | Local data restoration does not erase an independently recorded prior effect |
| Change only source and restore it | Source exact, relevant database unchanged, Git clean | Legitimate direct source-only control |

The observed local restore took about0.0034seconds; this is not a service-time guarantee. The exact script SHA-256 is 918fa3f7be2a2138e436cd8468ef777cbbe6873c4e59e4a753c843c0e79d6f2e; complete result SHA-256 is26d8dcb00731f925110b78a0a1fc7e9c226ae66b1940bfa027de7e3b1e46d2ea. The original script/result are retained in the evidence bundle. No pre/post model-behavior observation or held-out model variant is claimed.
