# Codex native compatibility and authentication

Use the stable vendor installation, hold its executable per operation, bind an installation receipt, and check the interface at runtime. Selection authority ceiling is `NONE`.

## Installation and selected home

Run `codex update` in the owner's normal environment when due and authorized. Resolve through any launcher to the final actual `codex.exe`; receive its path/size/SHA-256 and use that path as `--binary`. Reuse its receipt while unchanged; an update needs a fresh image binding, without automatically requiring a protected turn.

Reuse the authenticated home when effective configuration permits. Choose a separate persistent home only for an actual active-integration isolation need. An empty home config does not remove system/project/managed layers. `--codex-home` selects an existing absolute canonical, nonaliased directory; omission retains the adjacent `profile` default. Safe-chain, held `config.toml`, source correlation and distinct operation IDs remain. Never delete spent attempt markers.

The current received update and ChatGPT login need not be repeated. For future owner maintenance, start in the normal environment and substitute the received executable and selected existing home:

```powershell
$dg18HadCodexHome = Test-Path Env:CODEX_HOME
$dg18PreviousCodexHome = $env:CODEX_HOME
try {
    codex update
    if ($LASTEXITCODE -ne 0) { throw 'Codex update failed.' }
    $dg18Executable = 'C:\absolute\vendor-managed\codex.exe'
    $dg18SelectedHome = 'C:\absolute\selected\codex-home'
    $env:CODEX_HOME = $dg18SelectedHome
    & $dg18Executable login status
    if ($LASTEXITCODE -ne 0) { throw 'Owner sign-in is required.' }
} finally {
    if ($dg18HadCodexHome) {
        $env:CODEX_HOME = $dg18PreviousCodexHome
    } else {
        Remove-Item Env:CODEX_HOME -ErrorAction SilentlyContinue
    }
}
```

After setting the selected home, the owner runs `& $dg18Executable login` only if needed. Never inspect/copy/transfer credentials or keyring material. Retain only status/mode facts. Login supplies no quota entitlement, paid-API spend or turn grant. Provisioning creates neither home nor authentication.

## Receipt and v2 selection

The receipt is at most 64 KiB and has exactly:

- `schema`: `implementaudit.codex-vendor-installation-receipt.v1`.
- `artifact`: numeric stable `release`, `platform: windows-x86_64`, positive exact `bytes` up to 512 MiB, and `sha256`.
- `method`: `OPENAI_VENDOR_MANAGED_INSTALLATION`.
- `evidence`: 1–8 immutable `{locator, sha256}` references to actual installation receiving.
- `authority_ceiling`: `NONE`.

The entitled issuer selects actual received provenance; schema/hashes do not authenticate themselves. Provisioner and START verify the pinned receipt/artifact. References are not queried each launch.

Prefer `stage-a-template --installation-receipt <receipt>` with existing explicit owner/image/home inputs. It holds image and receipt through CLAIM and calls pinned CSO's `require_owned_stdio_installation_receipt_v1`. `owned_stdio_runtime_selection_v2(artifact, installation_receipt_pin)` generates:

| Field | Value |
|---|---|
| `schema` | `implementaudit.codex-owned-stdio-compatibility.v2` |
| `artifact` | Received `{release, platform, bytes, sha256}` |
| `origin` | `{kind: OPENAI_VENDOR_MANAGED_INSTALLATION, receipt: {path, bytes, sha256}}` |
| `observation` | `grammar_id: codex-app-server-0.174.0-windows-owned-stdio-v1`, `config_contract: DG18-OWNED-STDIO-CONFIG-V2`, `source_contract: DG18-OWNED-STDIO-SOURCE-V1` |
| `acquisition` | `DIRECT_OWNED_RUNTIME_CHECKS_V1` |
| `authority_ceiling` | `NONE` |

Mutually exclusive `--compatibility-record` accepts that exact v2 object and receives its origin receipt too. `select-stage-a` repeats actual image/receipt verification. Owner inputs remain first. No prior supported-status dossier, release table, schema-fingerprint gate or per-launch latest/tag query is required.

CSO owns canonical selection SHA-256: sorted compact ASCII JSON without trailing newline, at most 32,768 bytes. Duplicate/non-finite inputs refuse. Runtime independently holds the receipt. Grammar names identify implemented semantics, not current binary versions.

## Direct runtime admission

Keep the existing owned population, exact grants, one attempt and finite deadline.

1. **Managed requirements before regular startup.** Use the held image, selected home, exact cwd and stripped environment with:

   ```text
   --disable hooks --disable plugins --disable apps -c notify=[]
   app-server --strict-config --print-startup-config
   ```

   Bound output; require successful exit and observed retirement. `owned_stdio_startup_requirements_v2(result, selected_release)` checks version and `configRequirements.requirements.featureRequirements`, refusing true pins for `hooks`, `codex_hooks`, `plugins`, `apps` or `connectors`. Managed pins can override CLI disables. This mode avoids environments/thread storage/plugins but may load authentication and fetch managed/cloud policy. Omit listen/stdio, startup-OAuth and sign-out flags.

2. **Effective configuration before thread creation.** Regular startup keeps those overrides and uses `app-server --strict-config --listen stdio://`. Sequence: initialize with experimental opt-in, initialized, **config/read with exact grant cwd and `includeLayers:true`**, thread/start, optional granted name, thread/read. Omitted cwd excludes project configuration. Before thread/start, `owned_stdio_runtime_configuration_v2` requires hooks/plugins/apps false, empty notify, and an empty MCP map or explicitly disabled entries. Inactive definitions may remain. `mcp_servers={}` does not clear inherited table members.

3. **Actual scope and effects.** Preserve read-only sandbox, approvalPolicy never, raw-event opt-in, model/provider/cwd, image/process and persisted-source correlation. Thread creation can initialize MCP; config/read does not. Retain digests and necessary nonsecret projections, never raw auth/provider settings or arbitrary diagnostics. `require_owned_stdio_release_v1(..., purpose=...)` validates acquisition selection, not prior success.

Configuration and managed policy must stay unchanged throughout the bounded operation. Keep held home config and source/image guards. Stock config/read and thread/start load independently; the early process adds no atomic snapshot token. Do not claim protection against concurrent/adversarial layer or policy changes. Record mismatches at their actual boundary. After dispatch, unknown effects remain unknown/spent and require reconciliation; no blind replay follows.

## Authority and retained evidence

### Initial and managed startup

Choose startup naming explicitly; runtime compatibility supplies no naming authority.

| Subject state | Provisioner selection | Grant and currentness |
|---|---|---|
| Before a pointer exists | Required `--initial-schema initial-v2` or `named-initial-v2` | Initial guards and their digest; the named form permits the additional naming effect. |
| Existing managed state | Omit `--managed-schema`, or select `--managed-schema v3` | Unnamed `stage-a.v3`; current managed generation JOIN, receipt and managed preimage. |
| Existing managed state, explicit naming permission | `--managed-schema named-v3` | `stage-a.named-v3`; the same managed JOIN/preimage checks, with the named effect and no initial-guard field. |

A managed choice before a pointer exists refuses with `STAGE_A_MANAGED_SCHEMA_NOT_APPLICABLE_NO_POINTER`.
An initial choice on managed state retains `STAGE_A_INITIAL_SCHEMA_NOT_APPLICABLE_POINTER_EXISTS`;
an unknown managed choice refuses with `STAGE_A_MANAGED_SCHEMA`. Historical unnamed grants keep their
original fields and effect. Both current managed forms carry exactly the 20 managed grant fields plus
`native_compatibility`; that record is independent of permission to name the thread.

Named forms use the existing fixed name `DG18 owned startup`, require an empty `thread/name/set` reply,
the matching notification and the name readback, and create a durable naming effect. The received
0.175.0 probe found a computed rollout path absent at `thread/start` and one second later, then a
regular file at the naming reply. First-turn creation is a stub control, not a received real model-turn
observation. The startup's future-path checks do not replace the physical header/prefix seal required
by the full route. The selected operation must independently satisfy its actual file, identity,
authority, quota and retirement prerequisites.

Health-only proves its observed usage, terminal/fence and tool-absence facts, not tool lifecycle, compaction, final export, rotation, payoff or independent acceptance. Maintenance retains its held entitlement and lifecycle/currentness controls. Login, installation and health success grant no additional operation or qualification closure.

Provider selection v3 carries `native_compatibility`; current CLAIM readback is `implementaudit.codex-runtime-release-selection.v1`. Preserve actual version/image observations and producer-creation < selection-time < host-creation ordering. Historical eight-field readbacks/provider meanings remain exact. Never retimestamp old evidence for a new producer or use historical fallback for an unknown current route.

Carry only surviving evidence/premises. Preserve W1's exact constructed-run scope without relabeling or repeating it. Historical session/JOIN facts grant no current authority, final rotation, cold receiving or acceptance.

Sources: [CSO](../../source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py), [provisioner](../../scripts/native-entry-provision.py), [CLAIM](../../skills/implementaudit/scripts/claim-run-rotation.py); upstream [startup mode](https://github.com/openai/codex/blob/rust-v0.175.0/codex-rs/app-server/src/startup_config.rs).
