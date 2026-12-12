#!/usr/bin/env python3
"""Exact real-tokenizer transport controls for the one-allocation correction.

This is a source-bound component control, not CLAIM/CHP admission, full rotation
or terminal resource qualification. The candidate's unchanged counter function
and exact subprocess program execute; only module loading is restricted to the
closed definitions needed by this pure counter. Product code is not mocked.
"""
from __future__ import annotations
import argparse,ast,hashlib,json,os,resource,subprocess,sys,time,types,unittest
from pathlib import Path
from unittest import mock
sys.dont_write_bytecode=True
SELECTED=('MAX_SOURCE_BYTES','TOKENIZER_SHA256','_TOKEN_COUNTER','RotationError','sha256','canonical_bytes','count_rotation_tokens_v1')

def pin(p):
    p=Path(p).resolve(strict=True);b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

def definitions(p):
    raw=Path(p).read_bytes();tree=ast.parse(raw,filename=str(p));chosen={}
    for node in tree.body:
        names=([node.name] if isinstance(node,(ast.FunctionDef,ast.ClassDef)) else
               [t.id for t in node.targets if isinstance(t,ast.Name)] if isinstance(node,ast.Assign) else [])
        for name in set(names)&set(SELECTED):
            if name in chosen:raise ValueError('duplicate selected source definition')
            chosen[name]=node
    if set(chosen)!=set(SELECTED):raise ValueError('missing exact counter definition')
    return raw,chosen

def load(p):
    raw,nodes=definitions(p);m=types.ModuleType('source_bound_exact_counter')
    m.__dict__.update(hashlib=hashlib,json=json,os=os,Path=Path,subprocess=subprocess,sys=sys)
    exec(compile(ast.Module(body=[nodes[n] for n in SELECTED],type_ignores=[]),str(p),'exec'),m.__dict__)
    return m,raw,nodes

class ExactTokenInputAllocation(unittest.TestCase):
    def test_only_payload_allocation_expression_changes(self):
        a=ast.dump(BASE_NODES['count_rotation_tokens_v1'],include_attributes=False)
        altered=ast.parse(BASE_RAW).body
        expected=BASE_RAW.replace(b"payload = encoding + b'\\0' + canonical_bytes([raw.decode('utf-8', 'strict') for raw in population])",b"payload = b'\\0'.join((encoding, canonical_bytes([raw.decode('utf-8', 'strict') for raw in population])))")
        self.assertNotEqual(expected,BASE_RAW)
        self.assertEqual(expected,CAND_RAW)
        for name in SELECTED:
            if name!='count_rotation_tokens_v1':
                self.assertEqual(ast.dump(BASE_NODES[name],include_attributes=False),ast.dump(CAND_NODES[name],include_attributes=False))
    def capture(self,population):
        actual_run=subprocess.run;captured=[]
        def forward(argv,**kw):
            self.assertEqual(argv,[sys.executable,'-I','-B','-c',CAND._TOKEN_COUNTER])
            legacy=ENCODING+b'\0'+BASE.canonical_bytes([raw.decode('utf-8','strict') for raw in population])
            self.assertEqual(kw['input'],legacy)
            self.assertEqual(kw['timeout'],30);self.assertEqual(kw['check'],False)
            captured.append({'stdin_bytes':len(legacy),'stdin_sha256':hashlib.sha256(legacy).hexdigest()})
            return actual_run(argv,**kw)
        with mock.patch.object(subprocess,'run',side_effect=forward):
            result=CAND.count_rotation_tokens_v1(ENCODING,population)
        self.assertEqual(len(captured),1)
        ACTUAL.append({'population_bytes':[len(v) for v in population],'counts':result,**captured[0]})
        return result
    def test_real_counter_ascii_and_empty_population(self):
        self.assertEqual(self.capture((b'',b'hello',b'Hello, world!',b'123')),[0,1,4,1])
    def test_real_counter_unicode_and_embedded_nul_exact_wire(self):
        values=('سَلَام عليكم'.encode(),'😀'.encode(),b'line\nquoted "value"\\tail',b'a\0b')
        result=self.capture(values)
        self.assertEqual(len(result),4)
        self.assertTrue(all(type(x) is int and 0<x<=len(raw) for x,raw in zip(result,values)))
    def test_invalid_inputs_refuse_before_subprocess(self):
        cases=[(ENCODING+b'x',(b'hello',)),(ENCODING,()),(ENCODING,(b'a',)*5),
               (ENCODING,(bytearray(b'x'),)),(ENCODING,(b'\xff',)),
               (ENCODING,(b'a'*(CAND.MAX_SOURCE_BYTES+1),))]
        with mock.patch.object(subprocess,'run',side_effect=AssertionError('subprocess after invalid input')):
            for encoding,population in cases:
                with self.subTest(kind=str(type(population))),self.assertRaises(CAND.RotationError):
                    CAND.count_rotation_tokens_v1(encoding,population)

def main():
    global BASE,BASE_RAW,BASE_NODES,CAND,CAND_RAW,CAND_NODES,ENCODING,ACTUAL
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True);p.add_argument('--encoding',type=Path,required=True)
    p.add_argument('--json-out',type=Path,required=True);a=p.parse_args()
    sources=[pin(v) for v in (a.baseline,a.candidate,a.encoding,Path(__file__))]
    if a.json_out.exists():raise ValueError('fresh result path required')
    BASE,BASE_RAW,BASE_NODES=load(a.baseline);CAND,CAND_RAW,CAND_NODES=load(a.candidate)
    ENCODING=a.encoding.read_bytes();ACTUAL=[];started=time.monotonic()
    bank=unittest.defaultTestLoader.loadTestsFromTestCase(ExactTokenInputAllocation)
    result=unittest.TextTestRunner(verbosity=2).run(bank)
    closed=[pin(v['path']) for v in sources];assert closed==sources,'source/input postimage changed'
    record={'schema':'dg18.token-input-one-allocation-controls.v1','scope':'EXACT_SOURCE_COMPONENT_COUNTER_NO_OWNER_ADMISSION',
            'source_bookends':sources,'source_bookends_unchanged':True,'tests_run':result.testsRun,
            'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
            'actual_counter_calls':ACTUAL,'wall_seconds':time.monotonic()-started,
            'raw_parent_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'raw_children_peak_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            'resource_award':False,'native_execution':False,'model_turns':0,'acceptance_awards':0}
    a.json_out.write_text(json.dumps(record,sort_keys=True,indent=2)+'\n');return not result.wasSuccessful()
if __name__=='__main__':raise SystemExit(main())
