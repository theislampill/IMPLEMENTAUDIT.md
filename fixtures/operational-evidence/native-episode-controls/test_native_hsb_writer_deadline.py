#!/usr/bin/env python3
"""Actual same-owner lock contention, with no native/model execution."""
import argparse
import importlib.util
import inspect
from pathlib import Path
import tempfile
import threading
import time
import sys
import unittest

sys.dont_write_bytecode=True
parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--owner-source',type=Path,required=True)
args,rest=parser.parse_known_args()
spec=importlib.util.spec_from_file_location('_deadline_hsb_owner',args.owner_source)
H=importlib.util.module_from_spec(spec);sys.modules[spec.name]=H;spec.loader.exec_module(H)
class Refusal(ValueError):pass
H.fail=lambda reason:(_ for _ in ()).throw(Refusal(reason))


class ActualWriterDeadline(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory(prefix='actual-hsb-deadline-')
        self.addCleanup(self.directory.cleanup);self.store=Path(self.directory.name)

    def test_real_contender_exits_at_deadline_before_holder_release(self):
        done=threading.Event();started=threading.Event();outcome=[]
        def contender():
            began=time.monotonic();started.set()
            try:
                # The baseline has no deadline operand: exercise its original
                # call and demonstrate it remains blocked beyond caller budget.
                kw={'deadline':began+.07} if 'deadline' in inspect.signature(H.writer_lock).parameters else {}
                with H.writer_lock(self.store,**kw):outcome.append('entered')
            except BaseException as exc:outcome.append(exc)
            finally:outcome.append(time.monotonic()-began);done.set()
        worker=None
        try:
            with H.writer_lock(self.store):
                worker=threading.Thread(target=contender);worker.start();self.assertTrue(started.wait(2))
                self.assertTrue(done.wait(.25),'existing writer waited beyond the declared deadline')
                self.assertIsInstance(outcome[0],Refusal)
                self.assertIn('deadline expired',str(outcome[0]))
                self.assertGreaterEqual(outcome[1],.06);self.assertLess(outcome[1],.25)
        finally:
            if worker is not None:worker.join(2)
        self.assertFalse(worker.is_alive())

    def test_default_retains_ordinary_blocking_and_same_lock_family(self):
        done=threading.Event()
        def contender():
            with H.writer_lock(self.store):done.set()
        worker=None
        try:
            with H.writer_lock(self.store):
                worker=threading.Thread(target=contender);worker.start()
                self.assertFalse(done.wait(.06))
        finally:
            if worker is not None:worker.join(2)
        self.assertTrue(done.is_set())

    def test_expired_malformed_and_uncontended_deadlines(self):
        for value in (time.monotonic()-1,float('nan'),True,float('inf')):
            with self.subTest(value=value),self.assertRaises(Refusal):
                with H.writer_lock(self.store,deadline=value):self.fail('invalid deadline entered')
        self.assertFalse((self.store/'.writer.lock').exists())
        with H.writer_lock(self.store,deadline=time.monotonic()+1):
            self.assertTrue((self.store/'.writer.lock').is_file())


if __name__=='__main__':unittest.main(argv=[sys.argv[0],*rest],verbosity=2)
