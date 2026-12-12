# HC02 receiving packet

This packet contains a bounded actual Claude Code 2.1.333 Read permission
allow/deny control. Read `permission-controls-report.md` and `receiving.json`
together. It is engineering evidence for a separate receiver, with authority
ceiling NONE and overall report state PARTIAL.

`publication-index.json` binds each public derivative member to its original
packet digest and records every transformation. The original packet index and
ZIP retain separate hashes in the author/reviewer records; they are not copied
into this public directory. Full raw profiles, native transcripts, HTTP bodies
and the executable remain outside this packet. Their digests and exact selected
rows are in `receiving.json`.

## Reproduce only in a new task-owned directory

Prerequisites: Linux x64, Python 3, bubblewrap with working user/PID namespaces,
and the exact official executable matching the report's SHA256. The existing
public kit is not changed by this supplemental packet. This reproduction uses
a shared network namespace with a fixed loopback provider; it does not prove
operating-system egress confinement. It supplies no remote credentials and
never forwards provider requests.

First create an empty task root and copy this packet's three `scripts/*.py`
files into its `scripts` directory. Create the directories `reports`, `config`,
`outputs`, `profiles`, `etc`, `work` and `canaries`, and the regular sentinel
file `.dg18-hc02-root` containing a brief ownership note. A preparation example
from the unpacked packet is:

```bash
python3 - /absolute/new-owned-hc02-root <<'PY'
from pathlib import Path
import shutil
import sys
root = Path(sys.argv[1]).resolve()
if root.exists():
    raise SystemExit('Refusing an existing root')
for name in ('reports', 'scripts', 'config', 'outputs', 'profiles', 'etc', 'work', 'canaries'):
    (root / name).mkdir(parents=True, exist_ok=True)
(root / '.dg18-hc02-root').write_text('Owned bounded HC02 control; authority NONE\n')
for name in ('run_controls.py', 'native_supervisor.py', 'capture_hook.py'):
    shutil.copyfile(Path('scripts') / name, root / 'scripts' / name)
PY
python3 /absolute/new-owned-hc02-root/scripts/run_controls.py --task-root /absolute/new-owned-hc02-root --binary /absolute/official-claude-2.1.333
```

The runner performs exactly one allow and one deny session, each bounded to
two model turns and a 25-second supervisor deadline. Its server supplies
constructed responses, including a native Read request; the native executable
must create the actual tool result. The settings files included here are
captured outputs for comparison; the runner writes equivalent case settings
into the new root. It refuses an already-started root rather than overwriting
prior evidence.

Evaluate the actual native transcript `permissionDecision`, matching tool-use
IDs, returned content/error, terminal `permission_denials`, hooks and cleanup.
Both cases may exit 0; exit status alone does not distinguish the permission
decision. Do not treat fixture usage counters, list-price costs or context
annotations as provider, billing, context, or DG18 authority.

## Publication identity

The actual native pair used the original scripts identified in the author packet.
This public derivative normalizes task-local paths and equivalent stdout output
formatting. `publication-index.json` retains every raw/public digest and change.
The native run is not relabelled as an execution of different source bytes.
