#!/usr/bin/env python3
"""Exact partial-preparation recovery adverses on real constructed owner subjects.

No synthetic event or configured grant in this fixture is native qualification.
The production owners and Git/file transitions execute without source bypasses.
"""
from __future__ import annotations
import argparse
import copy
import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[2]
OUT=None
METHODS=('test_partial_draft_changed_bytes_modes_links_and_population_refuse',
         'test_partial_archive_changed_manifest_and_profile_refuse',
         'test_native_owner_map_requires_exact_bytes_mode_and_closed_population',
         'test_existing_file_replacement_during_completion_refuses_before_epoch',
         'test_complete_direct_duplicate_refuses_and_actual_owner_resumes',
         'test_completed_read_refuses_missing_member_and_conflicting_allocation',
         'test_complete_read_cannot_recreate_removed_draft_directory',
         'test_existing_group_payoff_refusal_and_retention_remain_exact')


def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()+b'\n'


def load_bank():
    path=ROOT/'fixtures/canonical-state-rotation/protected_row_owner_test.py'
    spec=importlib.util.spec_from_file_location('preparation_reused_owner_controls',path)
    bank=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=bank
    spec.loader.exec_module(bank)
    bank.ROOT=ROOT
    return bank


class Interruption(BaseException):
    pass


class RecoveryAdverses(unittest.TestCase):
    def setUp(self):
        self.bank=load_bank()
        self.case=self.bank.ProtectedRowOwners('test_compact_actual_first_rotation_and_selective_archive_read')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.rows=[]

    def tearDown(self):
        if OUT is not None:
            (OUT/(self._testMethodName+'.json')).write_bytes(canonical({'schema':'dg18.preparation-recovery-adverse.v1',
                'native_qualification':False,'rows':self.rows}))

    def interrupt(self, operation, kind):
        case=self.case
        actual=case.helper._write_verified
        writes=[]
        def stop(path,raw,root,*args,**kwargs):
            result=actual(path,raw,root,*args,**kwargs)
            if (path.name.endswith('-owner-map.json') if kind=='map'
                else path.parent.name=='draft' and path.name=='STATE.md'):
                writes.append(str(path))
                raise Interruption('actual exclusive write completed')
            return result
        with mock.patch.object(case.helper,'_write_verified',side_effect=stop):
            with self.assertRaises(Interruption): operation()
        self.assertEqual(len(writes),1)
        return Path(writes[0])

    def fixture_bytes(self,path,raw):
        # The actual owner produces 0444 leaves. Construct the hostile bytes
        # under fixture ownership, then restore that exact mode before testing.
        mode=path.stat().st_mode&0o777
        path.chmod(mode|0o200)
        try:path.write_bytes(raw)
        finally:path.chmod(mode)

    def no_effect_refusal(self,label,operation,reason=None):
        case=self.case
        before=self.bank.physical_snapshot(case.fixture)
        with self.assertRaises((case.helper.RotationError,case.owner.RotationError)) as caught:
            operation()
        after=self.bank.physical_snapshot(case.fixture)
        self.assertEqual(before,after)
        if reason: self.assertIn(reason,str(caught.exception))
        self.rows.append({'case':label,'reason':str(caught.exception),'snapshot_before':before,
                          'snapshot_after':after,'effects':0})

    def partial(self):
        self.case.actual_rotation()
        return self.interrupt(self.case.rotate,'draft')

    def test_partial_draft_changed_bytes_modes_links_and_population_refuse(self):
        path=self.partial();case=self.case;original=path.read_bytes();mode=path.stat().st_mode&0o777
        for label in ('bytes','mode','extra-draft','finalized-generation','symlink','hardlink'):
            with self.subTest(label=label):
                spare=case.fixture.repo/('saved-'+label)
                extra=path.parent/'foreign.json'
                final=path.parent.parent/'STATE.md'
                if label=='bytes': self.fixture_bytes(path,original+b'\n')
                elif label=='mode': path.chmod(0o600)
                elif label=='extra-draft': extra.write_bytes(b'foreign\n')
                elif label=='finalized-generation': final.write_bytes(original)
                else:
                    path.rename(spare)
                    if label=='symlink': os.symlink(spare,path)
                    else: os.link(spare,path)
                try: self.no_effect_refusal(label,case.rotate)
                finally:
                    if label=='bytes': self.fixture_bytes(path,original)
                    elif label=='mode': path.chmod(mode)
                    elif label=='extra-draft': extra.unlink()
                    elif label=='finalized-generation': final.unlink()
                    else:
                        path.unlink();spare.rename(path)
        result=case.rotate()
        self.assertEqual(result['status'],'ROTATED')
        case.compact_join(case.owner.require_current_generation_join_v1(case.context))
        self.rows.append({'restored_exact_subject_completed':result})

    def test_partial_archive_changed_manifest_and_profile_refuse(self):
        self.partial();case=self.case
        ref=case.helper._identity(case.transactions.CONTROLLER,'G0002')
        original=case.owner.read_ref(case.fixture.repo,ref)
        raw=case.owner.read_blob(case.fixture.repo,original)
        manifest=json.loads(raw)
        for label in ('representation','kind','calibration','predecessor','generation','entry'):
            changed=copy.deepcopy(manifest)
            if label=='representation': changed.pop('hot_archive_representation')
            elif label=='kind': changed['preparation_kind']='native-resume'
            elif label=='calibration': changed['calibration']['minimum_live_byte_reduction']+=1
            elif label=='predecessor': changed['predecessor']['head']='f'*40
            elif label=='generation': changed['preparation_generation_id']='G0003'
            else: changed['entries'][0]['sha256']='f'*64
            oid=case.fixture.blob(case.helper.canonical_bytes(changed))
            case.fixture.git('update-ref',ref,oid,original)
            try: self.no_effect_refusal(label,case.rotate)
            finally: case.fixture.git('update-ref',ref,original,oid)
        self.no_effect_refusal('row-profile-forced-downgrade',lambda:case.rotate('pointer-v2'),
                               'compact predecessor requires group-v1')
        result=case.rotate();self.assertEqual(result['status'],'ROTATED')
        self.rows.append({'unchanged_archive_completed':result})

    def native_map(self):
        case=self.case;case.actual_rotation();first=case.rotate()
        result=case.fixture.claim('--invalidate-continuity',case.transactions.CONTROLLER,
            '--boundary','host-reported-compaction','--event','constructed-partial-map-control')
        self.assertEqual(result.returncode,0,result.stderr.decode())
        token=result.stdout.decode().strip()
        operation=lambda:case.owner.resume_native_generation_v1(case.context,'host-reported-compaction',
            'G0003',first['pointer_token'],token)
        return self.interrupt(operation,'map'),operation

    def test_native_owner_map_requires_exact_bytes_mode_and_closed_population(self):
        path,operation=self.native_map();case=self.case;original=path.read_bytes();mode=path.stat().st_mode&0o777
        for label in ('map-bytes','map-mode','foreign-kind','unanchored-draft'):
            wrong=path.parent/'c02-correction-owner-map.json';draft=path.parent/'draft'
            if label=='map-bytes': self.fixture_bytes(path,original+b' ')
            elif label=='map-mode': path.chmod(0o600)
            elif label=='foreign-kind': wrong.write_bytes(original)
            else: draft.mkdir()
            try: self.no_effect_refusal(label,operation)
            finally:
                if label=='map-bytes': self.fixture_bytes(path,original)
                elif label=='map-mode': path.chmod(mode)
                elif label=='foreign-kind': wrong.unlink()
                else: draft.rmdir()
        result=operation();self.assertEqual(result['status'],'RESUMED')
        case.compact_join(case.owner.require_current_generation_join_v1(case.context))
        self.rows.append({'exact_map_completed':result})

    def test_existing_file_replacement_during_completion_refuses_before_epoch(self):
        path=self.partial();case=self.case;saved=path.read_bytes();mode=path.stat().st_mode&0o777
        original=case.helper._write_verified;hits=[]
        refs=case.fixture.git('for-each-ref','--format=%(refname) %(objectname)')
        def replace(target,raw,root,*args,**kwargs):
            value=original(target,raw,root,*args,**kwargs)
            if target.parent==path.parent and not hits:
                old=path.stat();path.rename(case.fixture.repo/'original-held-state')
                path.write_bytes(saved);path.chmod(mode)
                self.assertNotEqual((old.st_dev,old.st_ino),(path.stat().st_dev,path.stat().st_ino))
                hits.append(str(target))
            return value
        with mock.patch.object(case.helper,'_write_verified',side_effect=replace):
            with self.assertRaisesRegex(case.helper.RotationError,'physical identity changed'):
                case.rotate()
        self.assertEqual(len(hits),1)
        self.assertEqual(refs,case.fixture.git('for-each-ref','--format=%(refname) %(objectname)'))
        for ref in (case.owner.epoch_ref(case.context,'G0002'),case.owner.publication_ref(case.context,'G0002'),
                    case.owner.receipt_ref(case.context,'G0002')):
            self.assertIsNone(case.owner.read_ref(case.fixture.repo,ref))
        self.rows.append({'detected_same_bytes_replacement':hits,'no_epoch_publication_or_receipt':True,
                          'partial_inert_draft_completion_retained':self.bank.physical_snapshot(case.fixture)})

    def test_complete_direct_duplicate_refuses_and_actual_owner_resumes(self):
        case=self.case;case.actual_rotation()
        predecessor=case.owner.resolve_predecessor(case.context)
        operation=lambda:case.helper.prepare_canonical_draft(case.fixture.repo,case.fixture.run_root,
            case.transactions.CONTROLLER,'G0002',case.owner_map,predecessor,case.helper.calibration_contract_v1())
        prepared=operation();self.assertTrue(prepared['triggered'])
        self.no_effect_refusal('complete-ordinary-helper-duplicate',operation,'already used')
        result=case.rotate()
        self.assertEqual(result['status'],'ROTATED')
        case.compact_join(case.owner.require_current_generation_join_v1(case.context))
        self.rows.append({'actual_owner_received_complete_inert_preparation':result})

    def test_completed_read_refuses_missing_member_and_conflicting_allocation(self):
        case=self.case;case.actual_rotation()
        predecessor=case.owner.resolve_predecessor(case.context)
        prepared=case.helper.prepare_canonical_draft(case.fixture.repo,case.fixture.run_root,
            case.transactions.CONTROLLER,'G0002',case.owner_map,predecessor,case.helper.calibration_contract_v1())
        member=case.fixture.run_root/prepared['draft_path']/'draft-manifest.json'
        saved=member.read_bytes();mode=member.stat().st_mode&0o777
        original_read=case.helper._read_complete_preparation_v1
        hits=[]
        def remove_before_read(*args,**kwargs):
            member.unlink();hits.append('removed one completed member before actual reader')
            return original_read(*args,**kwargs)
        before_refs=case.fixture.git('for-each-ref','--format=%(refname) %(objectname)')
        with mock.patch.object(case.helper,'_read_complete_preparation_v1',side_effect=remove_before_read):
            with self.assertRaisesRegex(case.helper.RotationError,'one complete inert archive and draft'):
                case.rotate()
        self.assertEqual(len(hits),1);self.assertFalse(member.exists())
        self.assertEqual(before_refs,case.fixture.git('for-each-ref','--format=%(refname) %(objectname)'))
        member.write_bytes(saved);member.chmod(mode)
        original_prepare=case.helper.prepare_canonical_draft
        injected=[]
        def conflict(*args,**kwargs):
            try: return original_prepare(*args,**kwargs)
            except case.helper._CompletePreparationV1:
                oid=case.fixture.blob(b'constructed conflicting epoch; no authentic history\n')
                ref=case.owner.epoch_ref(case.context,'G0002')
                case.fixture.git('update-ref',ref,oid,'0'*40)
                injected.append((ref,oid));raise
        with mock.patch.object(case.helper,'prepare_canonical_draft',side_effect=conflict), \
             mock.patch.object(case.helper,'_read_complete_preparation_v1',side_effect=AssertionError('read past conflict')):
            with self.assertRaisesRegex(case.owner.RotationError,'existing recovery owner'):
                case.rotate()
        self.assertEqual(len(injected),1)
        for ref in (case.owner.publication_ref(case.context,'G0002'),case.owner.receipt_ref(case.context,'G0002')):
            self.assertIsNone(case.owner.read_ref(case.fixture.repo,ref))
        self.rows.append({'missing_member_not_recreated':hits,'conflicting_allocation_retained':injected,
                          'no_owner_publication_or_receipt':True})

    def test_complete_read_cannot_recreate_removed_draft_directory(self):
        case=self.case;case.actual_rotation()
        predecessor=case.owner.resolve_predecessor(case.context)
        prepared=case.helper.prepare_canonical_draft(case.fixture.repo,case.fixture.run_root,
            case.transactions.CONTROLLER,'G0002',case.owner_map,predecessor,case.helper.calibration_contract_v1())
        draft=case.fixture.run_root/prepared['draft_path']
        saved=case.fixture.repo/'original-complete-draft'
        original=case.helper._directory_handle;hits=[]
        @contextlib.contextmanager
        def remove_before_open(path,root,**kwargs):
            if path==draft and 'create' in kwargs and not hits:
                self.assertFalse(kwargs['create'])
                draft.rename(saved);hits.append(str(draft))
            with original(path,root,**kwargs) as value:
                yield value
        refs=case.fixture.git('for-each-ref','--format=%(refname) %(objectname)')
        with mock.patch.object(case.helper,'_directory_handle',side_effect=remove_before_open):
            with self.assertRaisesRegex(case.helper.RotationError,'directory custody is unavailable'):
                case.rotate()
        self.assertEqual(len(hits),1);self.assertFalse(draft.exists())
        self.assertEqual(set(p.name for p in saved.iterdir()),{'STATE.md','ROADMAP.md','protected-state.json','draft-manifest.json'})
        self.assertEqual(refs,case.fixture.git('for-each-ref','--format=%(refname) %(objectname)'))
        self.rows.append({'actual_directory_removed_before_complete_reader_entry':hits,
                          'reader_recreated_directory':False,'refs_unchanged':True})

    def test_existing_group_payoff_refusal_and_retention_remain_exact(self):
        self.bank.modules()
        import archive_group_v3_test as groups
        case=groups.ArchiveGroupRealGit('test_payoff_refusal_keeps_retained_archive_semantics_with_group_profile')
        try:
            case.setUp();case.test_payoff_refusal_keeps_retained_archive_semantics_with_group_profile()
            self.rows.append({'unchanged_incumbent_method':'ArchiveGroupRealGit.test_payoff_refusal_keeps_retained_archive_semantics_with_group_profile',
                'first_payoff_refusal_archived':True,'second_already_used_refusal':True,'draft_absent':True})
        finally: case.tearDown();case.doCleanups()


def main():
    global ROOT,OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root',type=Path,default=ROOT)
    parser.add_argument('--evidence-directory',type=Path,required=True)
    parser.add_argument('--method',choices=METHODS)
    parser.add_argument('--child',action='store_true')
    args=parser.parse_args();ROOT=args.repo_root.absolute();OUT=args.evidence_directory.absolute()
    OUT.mkdir(parents=True,exist_ok=True)
    os.environ['R0039_CLAIM_EVIDENCE_DIR']=str(OUT/'claim-controls')
    if args.child:
        if args.method is None: parser.error('--child requires one exact method')
        suite=unittest.defaultTestLoader.loadTestsFromName('RecoveryAdverses.'+args.method,sys.modules[__name__])
        started=time.monotonic();result=unittest.TextTestRunner(verbosity=2).run(suite)
        record={'method':args.method,'tests_run':result.testsRun,'skipped':len(result.skipped),
            'failures':len(result.failures),'errors':len(result.errors),'successful':result.wasSuccessful(),
            'seconds':time.monotonic()-started,'raw_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'native_or_terminal_resource_qualification':False}
        (OUT/(args.method+'.result.json')).write_bytes(canonical(record))
        return 0 if result.wasSuccessful() and result.testsRun==1 and not result.skipped else 1
    rows=[]
    for method in (args.method,) if args.method else METHODS:
        argv=[sys.executable,'-B',str(Path(__file__).absolute()),'--repo-root',str(ROOT),
            '--evidence-directory',str(OUT),'--method',method,'--child']
        result=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
        (OUT/(method+'.log')).write_bytes(result.stdout)
        sys.stdout.buffer.write(result.stdout);sys.stdout.buffer.flush()
        rows.append({'method':method,'returncode':result.returncode,'log_sha256':hashlib.sha256(result.stdout).hexdigest()})
    record={'schema':'dg18.preparation-recovery-adverse-census.v1','rows':rows,
            'fresh_process_per_method':True,'successful':all(row['returncode']==0 for row in rows)}
    (OUT/'CONTROL-CENSUS.json').write_bytes(canonical(record))
    return 0 if record['successful'] else 1

if __name__=='__main__': raise SystemExit(main())
