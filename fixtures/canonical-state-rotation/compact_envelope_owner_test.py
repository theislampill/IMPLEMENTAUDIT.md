#!/usr/bin/env python3
"""Exercise new columns-v2 through existing real owners on constructed subjects.

The independently received owner bank supplies the original operations. Only
the declared source representation changes; native events/grants stay fixture
stimuli and confer no authentic native or terminal resource qualification.
"""
from __future__ import annotations
import argparse
import contextlib
import copy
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

ROOT=Path(__file__).resolve().parents[2]
OUT=None
METHODS=('test_actual_typed_initial_update_and_model_reads',
         'test_initial_only_selection_and_preliminary_pair_refusals',
         'test_compact_actual_first_rotation_and_selective_archive_read',
         'test_compact_actual_recovery_after_pointer_cas',
         'test_compact_actual_native_resume_and_exact_model_selectors',
         'test_compact_actual_configured_c02_fresh_transition',
         'test_compact_and_grouped_cheap_path_refuse_downgrade_without_owner_map')
REUSED_BANK_SHA256='1f946a082ed282e08c4b0c1bb7d5641153141ccf3b7d1b70d87b6243f8fe3ea1'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,
                      allow_nan=False).encode()


class CompactEnvelopeMixin:
    def configure_constructed_bodies(self,bodies,artifact_texts):
        for body in bodies.values():
            body['protected_row_encoding']='columns-v2'
        typed=self.owner._load_typed_pair_module()
        projection=self.owner.projection_helper()._hot_projection_module
        self.factory.render_pair=lambda value:typed.render_frames(value,projection)

    def compact_join(self,joined):
        for role in ('state','roadmap'):
            body=json.loads(joined[role+'_bytes'].split(b'\n')[16])
            self.assertEqual(body['protected_row_encoding'],'columns-v2')
            self.assertEqual(body['schema_version'],'implementaudit.canonical-pair.v3')
            self.assertIsInstance(body['continuity'],list)
            self.assertIsInstance(body['transition'],list)
            self.assertTrue(any(row.get('schema_version')=='implementaudit.typed-archive-group.v1'
                                for row in body['archive_pointers']))

    def test_initial_only_selection_and_preliminary_pair_refusals(self):
        subject=self.actual_typed()
        before=physical_snapshot(subject)
        for value in (None,False,'columns-v3'):
            _,_,result=subject.prepare(subject.initial_facts(protected_row_encoding=value))
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'UNKNOWN_PROTECTED_ROW_ENCODING',result.stderr)
            self.assertEqual(physical_snapshot(subject),before)
        subject.publish_initial(subject.initial_facts(protected_row_encoding='columns-v2'))
        owner=subject.owner();helper=owner.projection_helper();chp=helper._hot_projection_module
        typed=owner._load_typed_pair_module()
        bodies={role:self.body(role) for role in ('STATE','ROADMAP')}
        stable=physical_snapshot(subject)
        keyed_envelopes=copy.deepcopy(bodies)
        for body in keyed_envelopes.values():body['protected_row_encoding']='columns-v1'
        wire_v1=typed.render_frames(keyed_envelopes,chp)
        wire_v2={role:(subject.run/(role+'.md')).read_bytes() for role in bodies}
        mixed=copy.deepcopy(bodies);mixed['ROADMAP']['protected_row_encoding']='columns-v1'
        with self.assertRaisesRegex(typed.TypedPairRefusal,'MIXED_PROTECTED_ROW_ENCODING'):
            typed.render_frames(mixed,chp)
        for state,roadmap in ((wire_v1['STATE'],wire_v2['ROADMAP']),
                              (wire_v2['STATE'],wire_v1['ROADMAP'])):
            with self.assertRaisesRegex(helper.RotationError,'MIXED_PROTECTED_ROW_ENCODING'):
                helper._preliminary_artifacts(state,roadmap)
        for profile,pair in (('columns-v1',wire_v1),('columns-v2',wire_v2)):
            parsed=helper._preliminary_bodies_v1(pair['STATE'],pair['ROADMAP'])
            self.assertEqual(helper._select_archive_profile({'bodies':parsed},None),'group-v1')
            with self.assertRaisesRegex(helper.RotationError,'compact predecessor requires group-v1'):
                helper._select_archive_profile({'bodies':parsed},'pointer-v2')
            self.assertEqual(parsed['STATE']['protected_row_encoding'],profile)
        self.assertEqual(physical_snapshot(subject),stable)
        invalidation=subject.claim('--invalidate-continuity',self.typed_tests.CONTROLLER,
            '--boundary','manual-resume','--event','constructed-v2-profile-override-refusal')
        self.assertEqual(invalidation.returncode,0,invalidation.stderr.decode())
        stable=physical_snapshot(subject)
        for selector in (None,False,'columns-v1','columns-v2'):
            facts=self.typed_tests.UpdateHelpers.update_facts(self,protected_row_encoding=selector)
            _,_,result=subject.prepare(facts)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'PROTECTED_ROW_ENCODING_DOWNGRADE',result.stderr)
            self.assertEqual(physical_snapshot(subject),stable)
        self.details.update(known_initial_profiles=['columns-v1','columns-v2'],
            unknown_marker='columns-v3',supplied_update_selector_refused=True,
            mixed_pair_refused_before_artifact_intake=True,compact_archive_profile='group-v1')

    def test_compact_actual_configured_c02_fresh_transition(self):
        modules()
        import c02_publication_test as corrections
        class Case(CompactEnvelopeMixin,corrections.ConfiguredIssuerPublication):
            pass
        case=Case('test_configured_reader_materializes_append_and_distinct_fresh_transition')
        try:
            case.setUp()
            case.test_configured_reader_materializes_append_and_distinct_fresh_transition()
            joined=case.owner.require_current_generation_join_v1(case.context)
            case.compact_join(joined)
            self.details.update(actual_c02_receipt=joined['receipt_token'],
                issuer_scope='existing configured file issuer with constructed decision and source lease',
                marker_preserved=joined['marker_oid']==case.joined['marker_oid'])
        finally:case.doCleanups()

    def test_actual_typed_initial_update_and_model_reads(self):
        s = self.actual_typed()
        path, output, prepared, first = s.publish_initial(s.initial_facts(protected_row_encoding='columns-v2'))
        self.assertEqual(first['status'], 'PUBLISHED')
        keyed_values = copy.deepcopy(s.groups())
        snapshots = []
        for stage in ('INITIAL', 'UPDATE'):
            wire = {role: (s.run / (role + '.md')).read_bytes() for role in ('STATE', 'ROADMAP')}
            before = physical_snapshot(s)
            for role in ('STATE', 'ROADMAP'):
                raw = s.claim('--read-canonical-state', self.typed_tests.CONTROLLER, '--role', role)
                self.assertEqual((raw.returncode, raw.stdout), (0, wire[role]), raw.stderr.decode())
                view = s.claim('--read-canonical-state', self.typed_tests.CONTROLLER, '--role', role, '--model-view')
                self.assertEqual(view.returncode, 0, view.stderr.decode())
                value = json.loads(view.stdout)
                self.assertEqual(view.stdout, canonical(value) + b'\n')
                self.assertEqual(value['schema'], 'implementaudit.canonical-model-view.v1')
                self.assertEqual(value['authority_ceiling'], 'NO_CURRENTNESS_AUTHORITY')
                self.assertEqual(value['source_sha256'], digest(wire[role]))
                self.assertEqual(value['body']['protected_row_encoding'], 'columns-v2')
                self.assertIsInstance(value['body']['continuity'], dict)
                wire_body = json.loads(wire[role].split(b'\n')[16])
                self.assertIsInstance(wire_body['continuity'], list)
                self.assertIsNone(wire_body['transition'])
                if role == 'STATE':
                    rows = value['body']['payload']['instructions']['value']
                    self.assertIn('status', rows[0])
                    self.assertIsInstance(rows[1][rows[0].index('status')], str)
            read = s.work / ('model-snapshot-' + stage)
            read.mkdir()
            argv = [sys.executable, '-B', s.scripts / 'read-canonical-pair.py', '--run-root', s.run,
                    '--output', read, '--native-guards']
            for suffix in ([], ['--verify-current']):
                result = self.typed_tests.command(argv + suffix, s.repo)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual({role: (read / (role + '.md')).read_bytes() for role in wire}, wire)
            self.assertEqual(physical_snapshot(s), before)
            snapshots.append({'stage': stage, 'pair': {role: digest(raw) for role, raw in wire.items()}})
            if stage == 'INITIAL':
                invalidation = s.claim('--invalidate-continuity', self.typed_tests.CONTROLLER,
                    '--boundary', 'manual-resume', '--event', 'constructed-columns-update')
                self.assertEqual(invalidation.returncode, 0, invalidation.stderr.decode())
                facts = self.typed_tests.UpdateHelpers.update_facts(self)
                self.assertNotIn('protected_row_encoding', facts)
                path, output, prepared = s.prepared(facts)
                published = s.publish(path, prepared['manifest_sha256'])
                self.assertEqual(published.returncode, 0, published.stderr.decode())
        owner = s.owner()
        rows, loaded = owner._typed_closure({'compiler_sha256': s.admission['selection']['sha256']}, owner.projection_helper())
        for name in ('canonical_typed_pair.py', 'compile-work-graph.py'):
            selected = [row for row in rows if Path(row['path']) == s.scripts / name]
            self.assertEqual(len(selected), 1)
            self.assertEqual(selected[0]['sha256'], loaded[name])
        self.details.update(actual_publication=snapshots, full_typed_closure=rows,
                            original_group_population=sorted(keyed_values['STATE']))



def load_bank():
    path=ROOT/'fixtures/canonical-state-rotation/protected_row_owner_test.py'
    raw=path.read_bytes()
    if digest(raw)!=REUSED_BANK_SHA256:
        raise ValueError('exact independently received owner fixture is required')
    spec=importlib.util.spec_from_file_location('compact_envelope_reused_owner_bank',path)
    bank=importlib.util.module_from_spec(spec);sys.modules[spec.name]=bank
    spec.loader.exec_module(bank);bank.ROOT=ROOT;bank.OUT=OUT
    return bank


def main():
    global ROOT,OUT,physical_snapshot,modules
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root',type=Path,default=ROOT)
    parser.add_argument('--evidence-directory',type=Path,required=True)
    parser.add_argument('--method',choices=METHODS)
    parser.add_argument('--child',action='store_true')
    args=parser.parse_args();ROOT=args.repo_root.absolute();OUT=args.evidence_directory.absolute()
    OUT.mkdir(parents=True,exist_ok=True)
    os.environ['R0039_CLAIM_EVIDENCE_DIR']=str(OUT/'claim-controls')
    if args.child:
        if args.method is None:parser.error('--child requires one exact method')
        bank=load_bank();physical_snapshot=bank.physical_snapshot;modules=bank.modules
        class ActualOwners(CompactEnvelopeMixin,bank.ProtectedRowOwners):
            def setUp(self):
                super().setUp()
                self.details.update(profile='columns-v2',scope='ACTUAL_OWNERS_CONSTRUCTED_NEW_PROFILE_SUBJECTS',
                                    reused_bank_sha256=REUSED_BANK_SHA256)
        suite=unittest.TestSuite([ActualOwners(args.method)])
        started=time.monotonic();result=unittest.TextTestRunner(verbosity=2).run(suite)
        record={'method':args.method,'tests_run':result.testsRun,'skipped':len(result.skipped),
            'failures':len(result.failures),'errors':len(result.errors),'successful':result.wasSuccessful(),
            'seconds':time.monotonic()-started,'raw_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'native_qualification':False,'terminal_resource_qualification':False}
        (OUT/(args.method+'.result.json')).write_bytes(canonical(record)+b'\n')
        return 0 if result.wasSuccessful() and result.testsRun==1 and not result.skipped else 1
    rows=[]
    for method in (args.method,) if args.method else METHODS:
        argv=[sys.executable,'-B',str(Path(__file__).absolute()),'--repo-root',str(ROOT),
            '--evidence-directory',str(OUT),'--method',method,'--child']
        result=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
        (OUT/(method+'.log')).write_bytes(result.stdout)
        sys.stdout.buffer.write(result.stdout);sys.stdout.buffer.flush()
        rows.append({'method':method,'returncode':result.returncode,'log_sha256':digest(result.stdout)})
    record={'schema':'dg18.compact-envelope-owner-census.v1','rows':rows,
            'fresh_process_per_method':True,'successful':all(row['returncode']==0 for row in rows)}
    (OUT/'CONTROL-CENSUS.json').write_bytes(canonical(record)+b'\n')
    return 0 if record['successful'] else 1


if __name__=='__main__':raise SystemExit(main())
