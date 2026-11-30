# Raw cutoff on one retained C02 connection

`RawCutoffConnection` observes one explicit text turn on an exclusively supplied, already-running Linux child. It extends the producer metadata peer. The caller arranges `close()` in a `finally` block after adoption. The source has no launcher or production selector. Sending `turn/start` to a product would have effects and requires separate runtime authority.

| Operation | Observable result |
| --- | --- |
| `RawCutoffConnection(process, workspace, **limits)` | Adopts the original binary pipes, retained reader and pidfd under the existing transport contract. |
| `allocate()` | Sends the usual client info plus `capabilities.experimentalApi=true`, then fully writes `initialized`, then sends the usual read-only, never-approval, cwd-bound start plus `experimentalRawEvents=true`. Joins the exact producer reply and announcement in either order. |
| `observe_turn(text)` | After allocation, sends one `turn/start` with the observed thread ID and one exact text input. Waits for the written request, matching turn reply, start, raw usage, window, successful terminal and idle thread. Reserves one `thread/read` with `includeTurns=false` and verifies the producer's full metadata reply. |
| `result.current()` | Checks the original handles, current receive epoch, pending input, lifetime and dual-clock age. A later byte or outgoing request permanently revokes this observation. |
| `read_thread()` | Returns the metadata peer's ordinary read token. Only the designated read produces a raw-cutoff observation. |
| `snapshot()`, `close()` | Provide the retained peer's observed prefix, actual counts and first failure, and its original release and cleanup record. A refusal raises and persists for the interval. |

## Records and limits

The Rust protocol pin is `openai/codex@3abf31016e5dce07567454292571151829135df0`. The raw capability, thread-start flag and raw notifications are experimental extensions. This facade observes a fresh allocation. It never opens the reported thread or home path. Its root, session, thread, turn, response and item identifiers retain their respective wire meanings.

| Record family | Accepted subset |
| --- | --- |
| Turn start and reply | Same nonempty turn ID, `inProgress`, empty full or `notLoaded` items, optional compatible root ID, no error or terminal-only timing. Either reply order is supported. |
| Typed user item | At most one observed user-message ID. Both lifecycle halves must match the supplied one-part text input, with empty or absent `text_elements`. Nullable client ID and optional signed 64-bit lifecycle times are supported. |
| Typed agent item | Started then completed exactly once per ID. Supports exact text, optional clocks and absent/null, `commentary`, `partial_answer` or `final_answer` phase. Moderation, citation, delivery and questions may be absent/null. An agent text delta must name an open agent item. Streamed deltas carry their own provenance. |
| Raw item | Ordered text-only `message` with a string role, including developer or user context. Input text is plain. Output text also permits optional/null annotations and logprobs arrays. A raw ID may be omitted, null or a string. Encrypted content and internal passthrough metadata may be absent/null. Declaration-only `additional_tools` accepts a bounded array of opaque JSON values. The receiver treats every declaration and role as data. |
| Usage | Exactly one matching `rawResponse/completed` with a qualifying response ID and exact arithmetic. Optional usage metadata permits a nullable string amount and opaque JSON metadata. One matching later `thread/tokenUsage/updated` must have a qualifying reported window and shape-valid last and total counters. |
| Ancillary | Matching idle or active status. Active blocks read reservation, and active after reservation refuses. A read-state notification requires an object with revision and nullable first-unread position. The designated read reply may carry a null read state. Attention metadata cannot establish completion or usage. |
| Terminal | A successful `turn/completed` follows the observed start and raw completion. All observed typed items must have completed. The singleton `summary` must equal the most recently completed eligible agent payload, with consistent optional clocks. With no eligible item, empty `notLoaded` is required. |

Eligibility requires a final-answer or absent/null phase and a scalar outside Rust's Unicode White_Space set. For example, vertical tab and U+2003 are whitespace. U+001C through U+001F are eligible nonblank text. A later ineligible completion preserves an earlier eligible selection. Terminal validation closes item collection immediately. Any later raw item, typed lifecycle or delta poisons the interval, including a whole pair received before or during the read. The window and the successful terminal can arrive in either order after raw usage. A matching outstanding turn reply and permitted ancillary records can arrive after terminal.

The inherited UTF-8, unique-member, finite-number, original-frame, cumulative-capture, request and time bounds apply. Caller text must be a scalar string of length 1 through `min(16384, frame_limit // 6)` and fit the serialized frame and capture. The one-turn operation admits at most `request_limit` distinct typed item IDs and `16 * request_limit` decoded records including ancillary records and the designated reply. A duplicate, malformed, foreign or unsupported record refuses the interval. Unsupported traffic includes server requests, approvals, hooks, tools/results, reasoning, multimodal content, compaction and unlisted methods. An observed refusal cannot determine earlier external effects.

## Reading the observation

The immutable result has `kind == "RAW_CUTOFF_INPUT_COMPATIBLE"`. Its `identity` gives the observed thread, session and absent/null/string path state. It exposes the joined `turn_id` and `root_turn_id`, actual `response_id`, `model`, `provider`, normalized read-only `usage`, `terminal_view`, `reported_window`, comparison constants and `headroom_bp`.

`records` is an ordered tuple of (method or reply label, receipt) pairs for this turn through its designated reply. `cutoff` is that final receipt. Each receipt gives a half-open `start:stop` span in `snapshot()["raw"]["stdout"]`, including LF, and its `epoch`, `wall_ms` and `monotonic_ns`. The original reader samples clocks when the completing chunk arrives. Split frames use that chunk's clocks. Coalesced frames can share clocks while retaining different epochs. Original bytes preserve optional-field presence, raw IDs and actual emission metadata, including distinctions that the joined fields or canonical normalized usage no longer show. Raw items have turn-level provenance. The wire supplies no per-response membership.

The comparison is `R0039-CONFIGURED-HEADROOM-v1` with `CONFIGURED_OPERATIONAL_HEADROOM_EXACT_USAGE_AT_CUTOFF` semantics, a configured budget of 258400 tokens and a maximum age of 30000 ms. Raw total usage supplies the numerator. The reported window must be at least the configured budget. Last/total estimates never replace exact raw usage. The unchanged canonical pure functions validate the raw counters and window record and compute ceiling basis points against the fixed budget. This comparison does not infer model calibration. Both wall and monotonic age must independently lie between zero and the maximum at the designated read, return and each successful currentness check.

Receipt and endpoint checks describe their sampling points. Capture size, seen counts, EOF and cleanup disclosures describe the retained prefix. Source/header custody, canonical claim/STATE/ROADMAP pairing, exclusive external writers, issuer, complete item census, lease, native admission and publication remain **UNBOUND**. The implementation instantiates no canonical owner, resolver, lease or publisher. Its controls use inert Python transcribers and synthetic frames.
