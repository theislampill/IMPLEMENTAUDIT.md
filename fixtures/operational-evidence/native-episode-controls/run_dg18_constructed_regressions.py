#!/usr/bin/env python3
"""Explicit old pure-bank receiving against current CAP/HSB source.

These historical banks already construct process/provider/route/native-JOIN
observations and do not create a canonical Git CLAIM repository. The current
ARM/latch/profile coupling therefore uses the narrowly named canonical-owner
seam below. Product source is unmodified; actual CLAIM/CAS/latch behavior is
qualified by the separate dg18_claim_maintenance_test.py bank. Every existing
method is still executed, with a closed expected census and exact source pins.
"""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import importlib.util
import importlib.machinery
import json
from pathlib import Path
import sys
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
BANKS = {'prefix':('test_dg18_maintenance_prefix.py','MechanicalMaintenancePrefix',13),
         'hold':('test_dg18_maintenance_hold.py','PersistentMaintenanceHold',17),
         'spend':('test_dg18_maintenance_spend.py','DurableMaintenanceSpend',24)}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo-root',type=Path,required=True)
parser.add_argument('--pending-source',type=Path,required=True)
parser.add_argument('--host-binding-source',type=Path,required=True)
parser.add_argument('--bank',choices=tuple(BANKS),required=True)
parser.add_argument('--fixture',type=Path,help='Exact named bank file; defaults to the repository fixture.')
parser.add_argument('--hold-fixture',type=Path,help='Exact retained hold bank used by the spend bank nested C-JOIN control.')
args = parser.parse_args()
root = args.repo_root.resolve(strict=True)
fixture = (args.fixture or root/'fixtures/operational-evidence/native-episode-controls'/BANKS[args.bank][0]).resolve(strict=True)
if fixture.name != BANKS[args.bank][0]:
    parser.error('the supplied fixture is not the closed named bank')
pending = args.pending_source.resolve(strict=True)
host_binding = args.host_binding_source.resolve(strict=True)


def pin(path):
    raw=path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


saved = sys.argv
sys.argv = [sys.argv[0],'--repo-root',str(root),'--pending-source',str(pending)]
if args.bank == 'prefix':
    sys.argv += ['--capture-fixture',str(root/'fixtures/operational-evidence/native-episode-controls/test_native_checkpoint_retention.py')]
if args.hold_fixture is not None:
    if args.bank != 'spend' or args.hold_fixture.name != BANKS['hold'][0]:
        parser.error('--hold-fixture is only the exact hold bank for spend')
    sys.argv += ['--hold-fixture',str(args.hold_fixture.resolve(strict=True))]
try:
    spec=importlib.util.spec_from_file_location('_dg18_explicit_'+args.bank,fixture)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
finally:
    sys.argv=saved
prefix = module if args.bank == 'prefix' else module.M
def declared_canonical_owner_seam(P, patches):
    for name in ('_dg18_arm_claim_latch_v1','_dg18_selected_claim_v1',
                 '_dg18_claim_effect_owner_v1','_dg18_require_denial_v1','_dg18_checked_effect_absence_v1'):
        if not callable(getattr(P,name,None)):
            raise AssertionError('current explicit canonical-owner seam target absent: '+name)
    replacements = {
        '_dg18_arm_claim_latch_v1':lambda *a,**k:contextlib.nullcontext(),
        '_dg18_selected_claim_v1':lambda *a,**k:(types.SimpleNamespace(),{}),
        '_dg18_claim_effect_owner_v1':lambda *a,**k:contextlib.nullcontext({}),
        '_dg18_require_denial_v1':lambda *a,**k:'CONSTRUCTED_CANONICAL_DENIAL_ALREADY_PRESENT',
        '_dg18_checked_effect_absence_v1':lambda *a,**k:P._dg18_effect_absence_v1()}
    for name,function in replacements.items():
        patch=mock.patch.object(P,name,side_effect=function)
        patches.enter_context(patch)


target=getattr(module,BANKS[args.bank][1])
names=unittest.defaultTestLoader.getTestCaseNames(target)
if len(names)!=BANKS[args.bank][2]:
    raise AssertionError('closed regression census changed: '+str(len(names)))
receipt={'scope':'EXISTING_PURE_METHODS_WITH_EXPLICIT_CANONICAL_CLAIM_LATCH_FIXTURE_SEAM',
         'bank':args.bank,'expected_methods':len(names),'methods':[target.__name__+'.'+name for name in names],
         'pending_source':pin(pending),'host_binding_source':pin(host_binding),'fixture':pin(fixture),
         'prefix_fixture':pin(Path(prefix.__file__)), 'capture_fixture':pin(Path(prefix.C.__file__)),
         'native_model_requests':0,'actual_canonical_claim_or_latch_evidence':False}
if args.hold_fixture is not None:
    receipt['nested_hold_fixture']=pin(args.hold_fixture.resolve(strict=True))
print(json.dumps(receipt,sort_keys=True),flush=True)
original_exec=importlib.machinery.SourceFileLoader.exec_module
with contextlib.ExitStack() as patches:
    def exact_fixture_owner_load(loader, loaded):
        path=Path(loader.path)
        target=path.name=='compaction-audit-pending.py'
        if target:
            # Includes the spend bank's nested, independently imported C-JOIN
            # fixture. Never rewrite the supplied product source or a variant.
            if path.resolve()==pending or path.read_bytes()!=pending.read_bytes():
                raise AssertionError('canonical-owner seam requires an exact temporary CAP copy')
            (path.parent/'host-session-binding.py').write_bytes(host_binding.read_bytes())
        original_exec(loader,loaded)
        if target:
            declared_canonical_owner_seam(loaded,patches)
    patches.enter_context(mock.patch.object(importlib.machinery.SourceFileLoader,'exec_module',exact_fixture_owner_load))
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(target))
sys.exit(0 if result.wasSuccessful() and result.testsRun==len(names) and not result.skipped else 1)
