# Comparing SessionMeta identity fields

`compare_session_meta_identity(first_line: bytes, identity: ThreadIdentity) -> HeaderAssociation` compares two supplied values in memory. The caller supplies the complete physical JSONL line, including LF. A compatible result has kind `SESSION_META_IDENTITY_FIELDS_COMPATIBLE` and reason `None`. It establishes two exact string equalities. For example, given an observed thread `child` and session `root`:

| Payload members (other required fields assumed) | Result |
|---|---|
| `"id":"child","session_id":"root"` | Compatible |
| `"id":"child","session_id":"other"` | `SESSION_ID_MISMATCH` |
| `"id":"root","session_id":"child"` | `THREAD_ID_MISMATCH` |
| `"id":"child"` with no session member | `SESSION_ID_MISMATCH`. An observed session of `child` would match. |
| `"id":"child","session_id":null` | `HEADER_PAYLOAD` |

The projection stores the original thread ID, session ID presence and value, effective session ID, ordinal presence and value, both timestamp strings, and the exact set of payload member names. Absent `session_id` uses `id` only for comparison. The ordinal can be absent, null or a u64 integer. The outer timestamp records write time and the payload timestamp records creation time. Neither string participates in comparison or ordering.

## Validation and custody

Exact built-in bytes are required. Other input types raise `TypeError` without conversion. An ordinary refusal has kind `REFUSED` and the first applicable reason in this order.

| Reason | Condition |
|---|---|
| `HEADER_SIZE` | Empty or over 262,144 bytes including LF. An oversized value is retained by reference without scanning, hashing or parsing. |
| `IDENTITY_SHAPE` | Expected exact `ThreadIdentity`, nonempty scalar thread and session strings up to 512 characters, and a consistent path. States `absent` and `null` require `None`. State `string` requires an absolute, NUL-free scalar path up to 4,096 characters. |
| `HEADER_FRAME` | Expected one literal LF at the end and strict UTF-8. |
| `HEADER_JSON` | Invalid JSON, BOM, duplicate member anywhere, non-scalar string, nonfinite literal or supported decoder limit exceeded. JSON whitespace within the physical line is preserved. |
| `HEADER_ENVELOPE` | Expected exactly string `timestamp`, `type` equal to `session_meta`, object `payload`, and optionally `ordinal` as described above. |
| `HEADER_PAYLOAD` | Required scalar string fields are `id`, `timestamp`, `cwd`, `originator` and `cli_version`. Both `id` and a present `session_id` must contain 1–512 characters. |
| `THREAD_ID_MISMATCH` | Payload `id` differs from the observed thread ID. |
| `SESSION_ID_MISMATCH` | Effective session ID differs from the observed session ID. |

Every byte-input result keeps the exact original bytes and their lowercase SHA256 digest, except that the oversized digest is `None`. The result snapshots a validated identity after the size check. Both mismatch results retain the header projection. Earlier refusals leave it absent. Both result dataclasses are frozen. Opaque numeric decimals are parsed transiently as decimals. The returned bytes preserve their original spelling.

## Producer source and limits

The comparison uses the persisted format from `openai/codex@3abf31016e5dce07567454292571151829135df0`. SessionMeta fields are flattened into the payload. Optional `git` remains a named member. All additional payload values are opaque after bounded JSON, duplicate-member and scalar checks. The result conveys no full Rust schema, profile, model or grant qualification.

| Source in the pinned revision | Contract used here |
|---|---|
| [protocol/src/protocol.rs](https://github.com/openai/codex/blob/3abf31016e5dce07567454292571151829135df0/codex-rs/protocol/src/protocol.rs#L3543-L3695) | Individual thread and root session IDs, flattened metadata and absent-only compatibility. |
| [history/src/lib.rs](https://github.com/openai/codex/blob/3abf31016e5dce07567454292571151829135df0/codex-rs/history/src/lib.rs#L623-L634) and [history/src/rollout_payload.rs](https://github.com/openai/codex/blob/3abf31016e5dce07567454292571151829135df0/codex-rs/history/src/rollout_payload.rs#L36-L43) | Tagged payload and optional ordinal. |
| [rollout/src/lib.rs](https://github.com/openai/codex/blob/3abf31016e5dce07567454292571151829135df0/codex-rs/rollout/src/lib.rs#L53-L81) | Separate outer timestamp and nullable ordinal decode. |
| [rollout/src/recorder.rs](https://github.com/openai/codex/blob/3abf31016e5dce07567454292571151829135df0/codex-rs/rollout/src/recorder.rs) | Creation timestamp and precomputed path (970–1029), metadata before pending records (1906–1925), named git field (2009–2033), write timestamp and LF (2099–2135). |
| [app-server thread processor](https://github.com/openai/codex/blob/3abf31016e5dce07567454292571151829135df0/codex-rs/app-server/src/request_processors/thread_processor.rs#L7128-L7180) | Observed thread ID, session ID and optional path are separate inputs. |

A caller can fabricate both arguments. Physical file existence and first-line acquisition, descriptor and process association, original-byte custody before comparison, use-time currentness, source revision and census remain **UNBOUND**. A reported path is only a string. No C02/OR acceptance, occurrence, lease, issuer, JOIN, independent host readback, runtime permission, resource backing, preservation or first-outcome receiver follows from compatibility.
