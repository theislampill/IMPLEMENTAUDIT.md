#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

bash scripts/check-installed-payload-self-contained.sh

mkdir -p "$tmp/skills/implementaudit"
cat >"$tmp/skills/implementaudit/SKILL.md" <<'BAD'
# Bad installed payload

Read fixtures/private-fixture.md before running this package.
Run tests/smoke.test.sh from the installed skill.
Use skills/implementaudit/scripts/repo-state.sh after install.
BAD

if bash scripts/check-installed-payload-self-contained.sh --scan-root "$tmp" >/tmp/payload-self-contained.out 2>&1; then
  printf 'installed-payload-self-contained.test: bad payload unexpectedly passed\n' >&2
  exit 1
fi
grep -F "repo-only path reference" /tmp/payload-self-contained.out >/dev/null || {
  printf 'installed-payload-self-contained.test: expected repo-only path diagnostic\n' >&2
  cat /tmp/payload-self-contained.out >&2
  exit 1
}

for variant in backslash mixed; do
  variant_root="$tmp/$variant"
  mkdir -p "$variant_root/skills/implementaudit"
  case "$variant" in
    backslash)
      printf '%s\n' 'Use skills\implementaudit\scripts\repo-state.sh after install.' \
        >"$variant_root/skills/implementaudit/SKILL.md"
      ;;
    mixed)
      printf '%s\n' 'Use skills/implementaudit\scripts/repo-state.sh after install.' \
        >"$variant_root/skills/implementaudit/SKILL.md"
      ;;
  esac
  if bash scripts/check-installed-payload-self-contained.sh \
      --scan-root "$variant_root" >"$tmp/$variant.out" 2>&1; then
    printf 'installed-payload-self-contained.test: %s path unexpectedly passed\n' \
      "$variant" >&2
    exit 1
  fi
  grep -F "repo-only path reference" "$tmp/$variant.out" >/dev/null || {
    printf 'installed-payload-self-contained.test: missing %s diagnostic\n' \
      "$variant" >&2
    cat "$tmp/$variant.out" >&2
    exit 1
  }
done

python -I -B - "$repo_root" "$tmp" "$BASH" <<'PY'
import os
from pathlib import Path
import subprocess
import sys

repo, temporary, bash = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
scanner = repo / 'scripts/check-installed-payload-self-contained.sh'
def run(name, row, expected, member='scripts/check-fixture.sh', source='owner', directory=False):
    root = temporary / ('route-' + name)
    skill = root / 'skills/implementaudit'
    target = skill / member
    target.parent.mkdir(parents=True, exist_ok=True)
    if directory:
        target.mkdir()
    else:
        target.write_text('#!/usr/bin/env bash\ntrue\n', encoding='utf-8')
    if name == 'root-only':
        root_checker = root / 'scripts/check-installed-payload-self-contained.sh'
        root_checker.parent.mkdir()
        root_checker.write_bytes(scanner.read_bytes())
    owner = skill / ('references/repo-state-comparison.md' if source == 'owner' else 'SKILL.md')
    owner.parent.mkdir(parents=True, exist_ok=True)
    owner.write_text(row + '\n', encoding='utf-8')
    result = subprocess.run([bash, str(scanner), '--scan-root', str(root)], capture_output=True, text=True)
    assert (result.returncode == 0) == expected, (name, result.stdout, result.stderr)
    print('installed-payload-self-contained: ' + name + ' ok')

valid='helper-route: scripts/check-fixture.sh|S|diagnosis|R|-|none|not-auto'
run('packaged-first-field', valid, True)
run('nested-member', valid.replace('scripts/check-fixture.sh','scripts/nested/check-fixture.sh'), True, 'scripts/nested/check-fixture.sh')
run('wrong-owner', valid, False, source='other')
for name, member in [('missing','scripts/check-missing.sh'),('root-only','scripts/check-installed-payload-self-contained.sh'),('traversal','scripts/../check-fixture.sh'),('absolute','/scripts/check-fixture.sh'),('backslash','scripts\\check-fixture.sh'),('mixed','scripts/nested\\check-fixture.sh'),('normalized-alias','scripts/./check-fixture.sh'),('double-slash','scripts//check-fixture.sh')]:
    run(name, valid.replace('scripts/check-fixture.sh',member), False)
run('directory',valid,False,directory=True)
run('six-fields', valid.rsplit('|',1)[0], False)
run('eight-fields', valid+'|extra', False)
for name, value in [('test','tests/smoke.test.sh'),('fixture','fixtures/secret.json'),('root-checker','scripts/check-repo-only.sh'),('repeat-first','scripts/check-fixture.sh')]:
    run('remaining-field-'+name,valid.replace('|none|','|'+value+'|'),False)
run('ordinary-reference','Run scripts/check-fixture.sh during installed use.',False)
run('repo-side-reference','Source repo maintenance uses scripts/check-fixture.sh.',True)
run('installed-source-layout','Source repo installed payload uses skills/implementaudit/scripts/check-fixture.sh.',False)

# A hardlink cannot turn an outside physical member into declaration authority.
root=temporary/'route-hardlink';skill=root/'skills/implementaudit'
(skill/'scripts').mkdir(parents=True);(skill/'references').mkdir()
outside=root/'outside.sh';outside.write_text('true\n',encoding='utf-8')
os.link(outside,skill/'scripts/check-fixture.sh')
(skill/'references/repo-state-comparison.md').write_text(valid+'\n',encoding='utf-8')
result=subprocess.run([bash,str(scanner),'--scan-root',str(root)],capture_output=True,text=True)
assert result.returncode!=0 and 'invalid packaged helper declaration' in result.stderr
print('installed-payload-self-contained: hardlink refusal ok')
PY

python -I -B - "$repo_root" "$tmp" "$BASH" <<'PY'
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

repo, temporary, bash = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
scanner = repo / 'scripts/check-installed-payload-self-contained.sh'
package_raw = (repo / 'package/implementaudit-package.json').read_bytes()
package = json.loads(package_raw)
fields = ('package_name', 'runtime_version', 'release_family', 'public_governor',
          'required_skills', 'internal_skills')
helper = 'scripts/check-fixture.sh'


def run(name, *, change=None, after=None, raw_change=None, compact=False,
        expected=True, diagnostic='invalid packaged inventory'):
    root = temporary / ('inventory-' + name)
    skill = root / 'skills/implementaudit'
    (skill / 'scripts').mkdir(parents=True)
    (skill / 'SKILL.md').write_text('# Constructed inventory fixture\n', encoding='utf-8')
    (skill / helper).write_text('#!/usr/bin/env bash\ntrue\n', encoding='utf-8')
    (skill / 'IMPLEMENTAUDIT_PACKAGE.json').write_bytes(package_raw)
    value = dict(schema='implementaudit.package-inventory.v1', artifact_role='standalone_compatibility',
                 source=dict(commit='1' * 40, tree='2' * 40, worktree_state='clean'),
                 **{field: package[field] for field in fields})
    value['members'] = [dict(path=member, bytes=len((skill / member).read_bytes()),
        sha256=hashlib.sha256((skill / member).read_bytes()).hexdigest())
        for member in sorted(('SKILL.md', 'IMPLEMENTAUDIT_PACKAGE.json', helper))]
    if change:
        change(value, skill)
    raw = (json.dumps(value, sort_keys=True, **({'separators': (',', ':')} if compact else {'indent': 2})) + '\n').encode()
    if raw_change:
        raw = raw_change(raw)
    inventory = skill / 'IMPLEMENTAUDIT_INVENTORY.json'
    inventory.write_bytes(raw)
    if after:
        try:
            after(root, skill, inventory)
        except OSError as error:
            if os.name == 'nt' and name.endswith('symlink'):
                print('installed-payload-inventory: ' + json.dumps(dict(case=name, skipped=str(error))))
                return
            raise
    result = subprocess.run([bash, str(scanner), '--scan-root', str(root)], capture_output=True, text=True)
    assert (result.returncode == 0) == expected, (name, result.returncode, result.stdout, result.stderr, raw)
    if expected:
        assert result.stdout == 'check-installed-payload-self-contained: ok\n' and result.stderr == '', (name, result.stdout, result.stderr)
    else:
        assert diagnostic in result.stderr, (name, diagnostic, result.stderr, raw)
    print('installed-payload-inventory: ' + json.dumps(dict(case=name, exit=result.returncode,
        expected=expected, stdout=result.stdout, stderr=result.stderr), sort_keys=True))


def row(value):
    return next(item for item in value['members'] if item['path'] == helper)


def path_change(value):
    def mutate(inventory, _skill):
        row(inventory)['path'] = value
    return mutate


def changed_payload(value, skill):
    target = skill / 'SKILL.md'
    target.write_text('Use scripts/check-fixture.sh during installed use.\n', encoding='utf-8')
    member = next(item for item in value['members'] if item['path'] == 'SKILL.md')
    member.update(bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest())


def foreign_package(value, skill):
    altered = copy.deepcopy(package)
    altered['runtime_version'] = 'foreign-version'
    raw = (json.dumps(altered, sort_keys=True) + '\n').encode()
    (skill / 'IMPLEMENTAUDIT_PACKAGE.json').write_bytes(raw)
    member = next(item for item in value['members'] if item['path'] == 'IMPLEMENTAUDIT_PACKAGE.json')
    member.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def missing_package(value, skill):
    value['members'] = [item for item in value['members'] if item['path'] != 'IMPLEMENTAUDIT_PACKAGE.json']
    (skill / 'IMPLEMENTAUDIT_PACKAGE.json').unlink()


def link_member(root, skill, _inventory, *, symbolic=False):
    target = skill / helper
    outside = root / 'outside.sh'
    target.rename(outside)
    if symbolic:
        target.symlink_to(outside)
    else:
        os.link(outside, target)


def link_inventory(root, _skill, inventory, *, symbolic=False):
    outside = root / 'outside-inventory.json'
    inventory.rename(outside)
    if symbolic:
        inventory.symlink_to(outside)
    else:
        os.link(outside, inventory)


def ancestor_symlink(root, skill, _inventory):
    target = skill / 'scripts'
    outside = root / 'outside-scripts'
    target.rename(outside)
    target.symlink_to(outside, target_is_directory=True)


def wrong_owner(_root, skill, inventory):
    inventory.rename(skill / 'OTHER_INVENTORY.json')


run('valid-member')
run('compact-valid-member', compact=True)
run('escaped-path-key', raw_change=lambda raw: raw.replace(b'"path"', b'"p\\u0061th"'))
run('source-repo-labelled-other-field', change=lambda value, _skill: value.update(note='Source repo uses scripts/check-fixture.sh.'))
run('malformed-json', raw_change=lambda raw: raw[:-2], expected=False)
run('duplicate-json-key', raw_change=lambda raw: raw.replace(b'{', b'{"schema":"duplicate",', 1), expected=False)
run('non-json-number', raw_change=lambda raw: raw.replace(b'{', b'{"extra":NaN,', 1), expected=False)
run('duplicate-member', change=lambda value, _skill: value['members'].append(copy.deepcopy(row(value))), expected=False)
run('wrong-schema', change=lambda value, _skill: value.update(schema='foreign.inventory'), expected=False)
run('wrong-role', change=lambda value, _skill: value.update(artifact_role='canonical_plugin'), expected=False)
run('wrong-package', change=lambda value, _skill: value.update(package_name='foreign-package'), expected=False)
run('foreign-embedded-package', change=foreign_package, expected=False)
run('missing-embedded-package', change=missing_package, expected=False)
run('wrong-source', change=lambda value, _skill: value['source'].update(commit='unbound'), expected=False)
run('wrong-owner', after=wrong_owner, expected=False, diagnostic='repo-only path reference')
run('other-field-repeat', change=lambda value, _skill: value.update(note=helper), expected=False, diagnostic='repo-only path reference')
run('same-line-other-field', compact=True, change=lambda value, _skill: value.update(note=helper), expected=False, diagnostic='repo-only path reference')
run('other-path-field', change=lambda value, _skill: value.update(extra={'path': helper}), expected=False, diagnostic='repo-only path reference')
run('other-key', change=lambda value, _skill: value.update({helper: 'ordinary value'}), expected=False, diagnostic='repo-only path reference')
run('ordinary-payload-reference', change=changed_payload, expected=False, diagnostic='repo-only path reference')
for name, value in [('absolute', '/scripts/check-fixture.sh'), ('traversal', 'scripts/../check-fixture.sh'),
                    ('backslash', 'scripts\\check-fixture.sh'), ('mixed', 'scripts/nested\\check-fixture.sh'),
                    ('dot-alias', 'scripts/./check-fixture.sh'), ('double-slash', 'scripts//check-fixture.sh'),
                    ('surrounding-space', ' scripts/check-fixture.sh'), ('control-character', 'scripts/check-fixture\n.sh'),
                    ('foreign-source-layout', 'skills/implementaudit/scripts/check-fixture.sh'),
                    ('foreign-tests-layout', 'tests/check-fixture.sh')]:
    run(name, change=path_change(value), expected=False)
run('wrong-size', change=lambda value, _skill: row(value).update(bytes=row(value)['bytes'] + 1), expected=False)
run('bool-size', change=lambda value, _skill: row(value).update(bytes=True), expected=False)
run('wrong-hash', change=lambda value, _skill: row(value).update(sha256='0' * 64), expected=False)
run('invalid-hash', change=lambda value, _skill: row(value).update(sha256='not-a-digest'), expected=False)
run('extra-member-field', change=lambda value, _skill: row(value).update(note='ordinary value'), expected=False)
run('missing-member', after=lambda _root, skill, _inventory: (skill / helper).unlink(), expected=False)
run('root-only-member', after=lambda root, skill, _inventory: (skill / helper).rename(root / 'check-fixture.sh'), expected=False)
run('unlisted-member', after=lambda _root, skill, _inventory: (skill / 'extra.txt').write_text('extra\n'), expected=False)
run('changed-member', after=lambda _root, skill, _inventory: (skill / helper).write_text('changed\n'), expected=False)
run('member-directory', after=lambda _root, skill, _inventory: ((skill / helper).unlink(), (skill / helper).mkdir()), expected=False)
run('member-hardlink', after=link_member, expected=False)
run('member-symlink', after=lambda root, skill, inventory: link_member(root, skill, inventory, symbolic=True), expected=False)
run('ancestor-symlink', after=ancestor_symlink, expected=False)
run('inventory-hardlink', after=link_inventory, expected=False)
run('inventory-symlink', after=lambda root, skill, inventory: link_inventory(root, skill, inventory, symbolic=True), expected=False)
run('inventory-directory', after=lambda _root, _skill, inventory: (inventory.unlink(), inventory.mkdir()), expected=False)
PY

printf 'installed-payload-self-contained.test: ok\n'
