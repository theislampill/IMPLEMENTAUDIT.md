#!/usr/bin/env python3
"""Read actual retained stage2/3 native artifacts with a changed current writer.

The receipt binds recovered exact bytes to the original completed rotations.
No capture/rotation is rerun and no native authority is manufactured. Default
DERIVE remains current-only; only the historical reference reader supplies the
source-owned historical writer identity.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode=True
parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--projection-source',type=Path,required=True)
parser.add_argument('--evidence-root',type=Path,required=True)
args,rest=parser.parse_known_args()
spec=importlib.util.spec_from_file_location('_native_writer_history_projection',args.projection_source)
P=importlib.util.module_from_spec(spec);sys.modules[spec.name]=P;spec.loader.exec_module(P)
OLD='8179efcd7ee6fbda6d1655918f8944a1b92ffd9563c9d806d6c385bcd54c942e'


class ActualWriterHistory(unittest.TestCase):
    def material(self,version):
        root=args.evidence_root/version
        manifest=json.loads((root/'protected-state.json').read_bytes())
        composition=json.loads((root/'composition.json').read_bytes())
        payload={role:P._v2_load_body((root/('final-'+role+'.md')).read_bytes(),role)['payload']
                 for role in ('STATE','ROADMAP')}
        refs=manifest['DERIVED_BINDINGS']['artifact_refs']
        artifacts={}
        for row in refs:
            if not row['artifact_id'].startswith('dg18-native-'):continue
            raw=(root/row['locator']).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),composition['native_files_sha256'][row['locator']])
            artifacts[row['artifact_id']]=raw
        self.assertEqual(len(artifacts),7)
        self.assertNotEqual(P.NATIVE_CHECKPOINT_WRITER_SHA256,OLD,'test requires an actually changed current writer')
        return payload,artifacts,refs,manifest['PRESERVED_PAYLOAD']['native_episode']

    def read(self,version):
        payload,artifacts,refs,expected=self.material(version)
        with mock.patch.object(Path,'resolve',side_effect=AssertionError('historical source must stay retired')), \
                mock.patch.object(Path,'open',side_effect=AssertionError('historical reader must use held bytes')):
            actual=P._v2_owned_native_checkpoints(payload,artifacts,refs)
        self.assertEqual(actual,expected)
        self.assertEqual(actual['authority_ceiling'],'NONE')
        self.assertEqual(actual['governor_context_evidence'],'UNPROVED')

    def test_actual_v1_original_rotated_native_artifacts_read_without_rewrite(self):self.read('v1')
    def test_actual_v2_original_rotated_native_artifacts_read_without_rewrite(self):self.read('v2')

    def test_actual_old_receipts_are_refused_by_current_derivation(self):
        for version in ('v1','v2'):
            _,artifacts,_,_=self.material(version)
            checkpoints={stage:artifacts['dg18-native-'+stage.lower()] for stage in ('W0','K1','K2','K3')}
            with self.subTest(version=version),self.assertRaisesRegex(P.ProjectionV2Error,'writer was not independently admitted'):
                P._v2_checkpoint_material(checkpoints)

    def test_retained_reference_cannot_relabel_old_wires_as_current(self):
        payload,artifacts,refs,_=self.material('v2')
        payload['STATE']['native_episode']['value']['contract_sha256']=P.NATIVE_CHECKPOINT_WRITER_SHA256
        with self.assertRaisesRegex(P.ProjectionV2Error,'writer was not independently admitted'):
            P._v2_owned_native_checkpoints(payload,artifacts,refs)

    def test_unknown_caller_writer_and_omitted_artifact_refuse(self):
        payload,artifacts,refs,_=self.material('v2')
        changed=copy.deepcopy(payload)
        changed['STATE']['native_episode']['value']['contract_sha256']='0'*64
        with self.assertRaises(P.ProjectionV2Error):P._v2_owned_native_checkpoints(changed,artifacts,refs)
        stages={stage:artifacts['dg18-native-'+stage.lower()] for stage in ('W0','K1','K2','K3')}
        with self.assertRaises(P.ProjectionV2Error):P._v2_checkpoint_material(stages,writer='0'*64)
        with self.assertRaises((P.ProjectionV2Error,KeyError)):
            P._v2_owned_native_checkpoints(payload,{k:v for k,v in artifacts.items() if k!='dg18-native-k3'},refs)

    def test_v1_nondefault_aliases_keep_the_actual_original_native_bytes(self):
        payload,artifacts,refs,expected=self.material('v1')
        reference=payload['STATE']['native_episode']['value']
        renamed={old:'historical-alias-'+name.lower() for name,old in reference['artifacts'].items()}
        reference['artifacts']={name:renamed[old] for name,old in reference['artifacts'].items()}
        refs=[{**row,'artifact_id':renamed.get(row['artifact_id'],row['artifact_id'])} for row in refs]
        actual=P._v2_owned_native_checkpoints(payload,{renamed[k]:v for k,v in artifacts.items()},refs)
        self.assertEqual(actual['values'],expected['values'])
        self.assertEqual(actual['protected_leaf_count'],expected['protected_leaf_count'])
        self.assertTrue(all(row['source_id'].startswith('historical-alias-') for row in actual['owner_map']))


if __name__=='__main__':unittest.main(argv=[sys.argv[0],*rest],verbosity=2)
