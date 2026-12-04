"""Constructed local discriminator: source restoration is not state recovery."""
import hashlib, json, pathlib, sqlite3, subprocess, tempfile, time

events = []
def command(args, cwd):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    events.append({"argv": args, "exit": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
    assert result.returncode == 0, events[-1]
    return result.stdout

def rows(path):
    with sqlite3.connect(path) as c:
        return c.execute("select id, value from records order by id").fetchall()

with tempfile.TemporaryDirectory(prefix="law-recovery-witness-") as tmp:
    root = pathlib.Path(tmp)
    command(["git", "init", "-q"], root)
    command(["git", "config", "user.name", "LAW local witness"], root)
    command(["git", "config", "user.email", "witness@example.invalid"], root)
    (root / ".gitignore").write_text("*.sqlite\neffects.json\n")
    source = root / "schema.sql"
    source.write_text("CREATE TABLE records(id INTEGER PRIMARY KEY, value TEXT NOT NULL);\n")
    command(["git", "add", ".gitignore", "schema.sql"], root)
    command(["git", "commit", "-qm", "constructed baseline"], root)
    db, backup = root / "state.sqlite", root / "backup.sqlite"
    with sqlite3.connect(db) as c:
        c.executescript(source.read_text())
        c.executemany("insert into records values (?, ?)", [(1, "retained-a"), (2, "retained-b")])
    with sqlite3.connect(db) as c, sqlite3.connect(backup) as b:
        c.backup(b)
    baseline = rows(db)
    source_before = hashlib.sha256(source.read_bytes()).hexdigest()
    source.write_text("-- changed migration\nDELETE FROM records WHERE id=2;\n")
    with sqlite3.connect(db) as c:
        c.execute("delete from records where id=2")
    (root / "effects.json").write_text('["constructed notification already observed"]\n')
    command(["git", "checkout", "HEAD", "--", "schema.sql"], root)
    clean = not command(["git", "status", "--porcelain"], root).strip()
    adverse = {"source_restored": hashlib.sha256(source.read_bytes()).hexdigest() == source_before,
               "git_clean": clean, "baseline_records": baseline, "current_records": rows(db),
               "state_recovered": rows(db) == baseline, "external_effect_erased": False}
    assert adverse["source_restored"] and adverse["git_clean"] and not adverse["state_recovered"]
    started = time.monotonic()
    with sqlite3.connect(backup) as b, sqlite3.connect(db) as c:
        b.backup(c)
    persistent_control = {"actual_records_restored": rows(db) == baseline,
                          "observed_local_restore_seconds": time.monotonic() - started,
                          "external_effect_still_present": (root / "effects.json").exists()}
    assert persistent_control["actual_records_restored"] and persistent_control["external_effect_still_present"]
    source.write_text("-- source-only edit\n")
    command(["git", "checkout", "HEAD", "--", "schema.sql"], root)
    source_only_control = {"source_restored": hashlib.sha256(source.read_bytes()).hexdigest() == source_before,
                           "state_unchanged": rows(db) == baseline,
                           "git_clean": not command(["git", "status", "--porcelain"], root).strip()}
    assert all(source_only_control.values())
    result = {"kind": "constructed_local_counterexample_and_matched_controls",
              "claim_limit": "No native/model, production recovery, elapsed-exposure reversal, or general service-time guarantee.",
              "adverse_git_only": adverse, "persistent_state_control": persistent_control,
              "source_only_control": source_only_control, "command_events": events}
    print(json.dumps(result, indent=2))
