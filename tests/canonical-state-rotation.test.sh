#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
if command -v python3 >/dev/null 2>&1; then py=(python3 -B)
elif command -v python >/dev/null 2>&1; then py=(python -B)
else printf 'canonical-state-rotation.test: Python is required\n' >&2; exit 1; fi
dg18_test_output="$(mktemp -d)"
trap 'rm -rf "$dg18_test_output"' EXIT
bash scripts/check-canonical-state-rotation.sh
# Exercise the deadline-sensitive terminal composition before the longer banks.
if "${py[@]}" -c 'import sys; raise SystemExit(0 if sys.platform == "linux" else 1)'; then
  "${py[@]}" fixtures/canonical-state-rotation/dg18_claim_discharge_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/public-terminal"
fi
"${py[@]}" tests/canonical_source_custody.py
"${py[@]}" tests/shell_companion_source_custody.py
"${py[@]}" fixtures/canonical-state-rotation/pending_state_loader_test.py
"${py[@]}" fixtures/canonical-state-rotation/protected_projection_v2_test.py
"${py[@]}" fixtures/canonical-state-rotation/archive_v2_test.py
"${py[@]}" fixtures/canonical-state-rotation/archive_group_v3_test.py
"${py[@]}" fixtures/canonical-state-rotation/windows_parent_replacement_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_resume_v2_test.py
"${py[@]}" fixtures/canonical-state-rotation/windows_job_test.py
"${py[@]}" fixtures/canonical-state-rotation/windows_qualification_test.py
"${py[@]}" fixtures/canonical-state-rotation/claim_transaction_test.py --each-test-in-fresh-process
"${py[@]}" fixtures/canonical-state-rotation/canonical_reader_test.py
"${py[@]}" fixtures/canonical-state-rotation/windows_custody_test.py
"${py[@]}" fixtures/canonical-state-rotation/owner_operation_deadline_test.py
"${py[@]}" fixtures/canonical-state-rotation/ref_group_test.py
"${py[@]}" fixtures/canonical-state-rotation/input_contract_test.py
"${py[@]}" fixtures/canonical-state-rotation/token_admission_test.py
"${py[@]}" fixtures/canonical-state-rotation/occurrence_preservation_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_input_adapter_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_preflight_test.py
"${py[@]}" fixtures/canonical-state-rotation/c02_native_source_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_episode_projection_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_preparation_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_window_v2_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_compatibility_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_release_selection_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_compatibility_provision_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_compatibility_start_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_compatibility_bso_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_health_entry_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_health_entry_journal_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_health_entry_profile_forwarding_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_observation_0174_test.py
"${py[@]}" fixtures/canonical-state-rotation/owned_stdio_source_boundaries_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_or_rotation_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_claim_test.py
"${py[@]}" fixtures/canonical-state-rotation/c02_projection_test.py
"${py[@]}" fixtures/canonical-state-rotation/c02_publication_test.py --each-test-in-fresh-process
"${py[@]}" fixtures/canonical-state-rotation/c02_cli_test.py
"${py[@]}" fixtures/canonical-state-rotation/c02_reader_test.py
"${py[@]}" fixtures/canonical-state-rotation/c02_owner_selection_test.py
"${py[@]}" fixtures/canonical-state-rotation/typed_publication_test.py --each-test-in-fresh-process
"${py[@]}" fixtures/canonical-state-rotation/legacy_resume_lease_test.py
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_native_checkpoint_retention.py --repo-root "$root"
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_native_checkpoint_projection.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --projection "$root/skills/implementaudit/scripts/canonical_hot_projection.py" --typed-source "$root/skills/implementaudit/scripts/canonical_typed_pair.py"
"${py[@]}" fixtures/canonical-state-rotation/native_writer_history_test.py --projection-source "$root/skills/implementaudit/scripts/canonical_hot_projection.py" --evidence-root "$root/fixtures/canonical-state-rotation/native-writer-history"
"${py[@]}" fixtures/canonical-state-rotation/native_writer_history_test.py --projection-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/canonical_hot_projection.py" --evidence-root "$root/fixtures/canonical-state-rotation/native-writer-history"
for dg18_bank in prefix hold spend; do
  "${py[@]}" fixtures/operational-evidence/native-episode-controls/run_dg18_constructed_regressions.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py" --bank "$dg18_bank"
done
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_dg18_maintenance_receiving.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py"
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_native_hsb_writer_deadline.py --owner-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py"
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_dg18_maintenance_audit_tail.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py"
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_dg18_maintenance_discharge.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py" --projection-source "$root/skills/implementaudit/scripts/canonical_hot_projection.py"
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_dg18_d_runtime_scope.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --json-out "$dg18_test_output/d-runtime-scope.json"
"${py[@]}" fixtures/operational-evidence/native-episode-controls/test_dg18_pre_d_lifecycle.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py"
"${py[@]}" fixtures/canonical-state-rotation/dg18_pre_d_lifecycle_test.py --repo-root "$root" --overlay "$root" --sender-overlay "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py"
"${py[@]}" fixtures/canonical-state-rotation/dg18_maintenance_sender_test.py --repo-root "$root" --pending-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py" --host-binding-source "$root/source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py" --source-owner-source "$root/source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py" --constructed-claim-latch
"${py[@]}" fixtures/canonical-state-rotation/dg18_versioned_pipe_peer_test.py --repo-root "$root" --json-out "$dg18_test_output/pipe-peer.json"
"${py[@]}" fixtures/canonical-state-rotation/dg18_claim_maintenance_test.py --repo-root "$root"
if "${py[@]}" -c 'import sys; raise SystemExit(0 if sys.platform == "linux" else 1)'; then
  "${py[@]}" fixtures/canonical-state-rotation/generation_retention_companion_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/retention-companion"
  "${py[@]}" fixtures/canonical-state-rotation/dg18_d_audit_current_read_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/current-generation-observation"
  "${py[@]}" fixtures/canonical-state-rotation/dg18_current_read_ref_batch_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/current-read-ref-batch"
  "${py[@]}" fixtures/canonical-state-rotation/dg18_join_ref_batch_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/current-join-ref-batch"
  "${py[@]}" fixtures/canonical-state-rotation/dg18_token_count_companion_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/same-read-token-count"
  "${py[@]}" fixtures/canonical-state-rotation/dg18_archive_ref_batch_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/archive-ref-batch"
  "${py[@]}" fixtures/canonical-state-rotation/dg18_health_rotation_bridge_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/health-rotation-positive" BridgeComposition.test_actual_native_health_rotation_and_receiving_bridge
  "${py[@]}" fixtures/canonical-state-rotation/dg18_health_rotation_bridge_test.py --repo-root "$root" --evidence-directory "$dg18_test_output/health-rotation-recovery" BridgeComposition.test_native_pointer_interruption_recovers_without_replaying_spent_window
else
  printf 'canonical-state-rotation.test: Linux companion/current-read/bridge/terminal controls not run on this platform; no qualification inferred\n'
fi
"${py[@]}" fixtures/canonical-state-rotation/native_checkpoint_publication_test.py
"${py[@]}" fixtures/canonical-state-rotation/native_checkpoint_rotation_test.py
printf 'canonical-state-rotation.test: deterministic source/archive controls ok; native transaction qualification is separately bound\n'
