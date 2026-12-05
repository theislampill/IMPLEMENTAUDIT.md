"""Native JOIN reader for an operator-owned archive comparison.

The operator supplies a private custody directory, actual native run and
authorized read operands. The governor selects results by their issued IDs.
Only this process's worker outcomes can enter completion. Restart never
resumes claims from JSON. This owner grants no publication or campaign credit.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
import copy
import json
import hmac
import secrets
import os
import re
import stat
import subprocess
import sys
import threading
import time
import types


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keep(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def ordinary(path, maximum):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, 'operand alias')
    before = path.lstat()
    def identity(s):
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= maximum,
            'operand is not a bounded ordinary file')
    with path.open('rb') as f:
        require(identity(os.fstat(f.fileno())) == identity(before), 'operand changed at open')
        raw = f.read(maximum + 1)
        require(identity(os.fstat(f.fileno())) == identity(before), 'operand changed during read')
    require(len(raw) == before.st_size and identity(before) == identity(path.lstat()), 'operand changed')
    return raw


def worker(request):
    """Read one content-bound inventory or bundle. No fetch or checkout."""
    started = time.monotonic_ns()
    path = Path(request['path'])
    raw = ordinary(path, 16 * 1024 * 1024)
    require(digest(raw) == request['sha256'], 'worker input digest changed')
    if request['format'] == 'inventory':
        lines = raw.splitlines()
    elif request['format'] == 'bundle':
        # Verify pack framing and its actual object-format checksum. Bundle refs
        # are in the header; do not install objects or contact a Git remote.
        header, sep, pack = raw.partition(b'\n\n')
        require(sep and header.splitlines()[0] == b'# v2 git bundle' and pack[:4] == b'PACK',
                'unsupported or incomplete v2 bundle')
        import hashlib
        require(len(pack) >= 32 and hashlib.sha1(pack[:-20]).digest() == pack[-20:],
                'bundle pack checksum mismatch')
        lines = [l for l in header.splitlines()[1:] if not l.startswith(b'-')]
    else:
        raise ValueError('unregistered worker format')
    require(0 < len(lines) <= 4096, 'unexpected ref population')
    refs = {}
    for line in lines:
        cols = line.decode('utf-8').split()
        require(len(cols) == 2 and re.fullmatch('[0-9a-f]{40}', cols[0]) and cols[1].startswith('refs/')
                and cols[1] not in refs, 'invalid or duplicate ref row')
        refs[cols[1]] = cols[0]
    return dict(node=request['node'], pid=os.getpid(), request=digest(encoded(request)),
                started=started, finished=time.monotonic_ns(), refs=refs, size=len(raw))


class NativeJoinReader:
    """Single owner, single dispatch, bounded capabilities. Methods are serialized."""

    def __init__(self, run, repo, custody, *, join, operands, reconcile_node, manifest_node, manifest, session, host_store):
        source = Path(__file__).resolve().parents[1] / 'skills/implementaudit/scripts/compile-work-graph.py'
        raw = ordinary(source, 1024 * 1024)
        # Exact source successors do not qualify a live native operation.
        require(digest(raw) in (
            '4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265',
            'f38775639b47d60451236728ad6fd4620bfb1169ccf993db59bf79b08770102a',
            '873654f68ee074029df44b6bc04e1d296d40d3ec7ea25282e22c9ed4bd91d334'),
                'unqualified native compiler')
        compiler = types.ModuleType('_native_join_compiler')
        compiler.__file__ = str(source)
        exec(compile(raw, str(source), 'exec'), compiler.__dict__)
        self.compiler = compiler
        self.run, self.repo, self.custody = map(Path, (run, repo, custody))
        self.join, self.operands = join, copy.deepcopy(operands)
        self.reconcile_node, self.session, self.host_store = reconcile_node, session, Path(host_store)
        self.manifest_node, self.manifest = manifest_node, Path(manifest)
        require(self.repo.resolve(strict=True) == self.repo and self.run.resolve(strict=True) == self.run
                and self.run.parent == self.repo / '.IMPLEMENTAUDIT' / 'runs', 'unbound run root')
        require(self.custody.parent.resolve(strict=True) == self.custody.parent
                and not self.custody.is_relative_to(self.repo), 'custody must be external')
        require(self.manifest.parent == self.run and self.manifest.name == 'archive-readback-manifest.json'
                and not os.path.lexists(self.manifest), 'scratch effect already exists or wrong path')
        self.graph = self._acquire()
        self.dispatch = compiler.select_native_frontier_v1(self.graph)
        self.host_binding = self._host(self.graph)
        admin=self.repo/'.git'
        require(admin.is_dir() and admin.resolve(strict=True)==admin, 'physical task-owned clone required')
        self.ledger=admin/('implementaudit-archive-'+digest(encoded([str(self.run),self.graph['binding']['claim']])))
        nodes = {n['id']: n for n in self.graph['nodes']}
        target = nodes[join]
        required = target['requires']
        require(target['kind'] == 'JOIN' and not target['optional'] and target['independent_results']
                and len(required) == 2 and sorted(x['format'] for x in operands.values()) == ['bundle','inventory'] and set(required) == set(operands) == set(self.dispatch['selected']),
                'cohort differs from selected required JOIN members')
        middle=nodes[reconcile_node]
        require(middle['kind']=='TASK' and middle['requires']==[join] and middle['effect']=='READ_ONLY'
                and middle['authorization']=='PERMITTED' and not middle['writes'], 'unadmitted comparison')
        successor = nodes[manifest_node]
        require(successor['kind'] == 'TASK' and successor['requires'] == [reconcile_node]
                and successor['authorization'] == 'PERMITTED' and successor['effect'] == 'PREPARATION'
                and successor['writes'] in (['path:' + self.manifest.relative_to(self.repo).as_posix()],
                                         ['semantic:scratch-manifest-records'])
                and successor['future_consumer'] is not None,
                'manifest effect not declared for the JOIN successor')
        for name, spec in self.operands.items():
            require(set(spec) == {'path','sha256','format'} and spec['format'] in ('inventory','bundle')
                    and re.fullmatch('[0-9a-f]{64}', spec['sha256']), 'unregistered operand')
            path = Path(spec['path'])
            require(path.is_relative_to(self.repo/'u5-archive-inputs') and path.resolve(strict=True) == path,
                    'operand outside designated inputs')
            identity = 'path:' + path.relative_to(self.repo).as_posix()
            sealed = self.graph['binding']['read_set'][identity]
            require(sealed == dict(status='PRESENT_FILE',
                    sha256=compiler._graph_hash([path.stat().st_mode & 4095, spec['sha256']])),
                    'operand differs from acquired graph input')
            n = nodes[name]
            require(n['reads'] == ['path:' + path.relative_to(self.repo).as_posix()] and not n['writes']
                    and not n['invalidators'] and n['effect'] == 'READ_ONLY' and n['authorization'] == 'PERMITTED',
                    'worker scope differs from declaration')
        require(len({os.path.normcase(s['path']) for s in self.operands.values()}) == len(required),
                'aliased worker input')
        self.verify_node=successor['future_consumer']['node']
        verify=nodes[self.verify_node]
        require(verify['requires']==[manifest_node] and verify['kind']=='TASK' and verify['effect']=='READ_ONLY'
                and set(verify['reads'])=={*successor['writes'],*(nodes[n]['reads'][0] for n in required)}
                and not verify['writes'] and verify['authorization']=='PERMITTED','unadmitted readback')
        self.custody.mkdir(mode=0o700)
        self.lock = threading.RLock()
        self.pool = None
        self.results, self.capabilities, self.accepted = {}, {}, {}
        self._signer=secrets.token_bytes(32)
        self.phase = 'READY'
        self.new_frontier = None
        keep(self.custody/'dispatch.json', encoded(self.dispatch))

    def _host(self,graph):
        helper=Path(self.compiler.__file__).with_name('host-session-binding.py')
        seal='f37015a4256d5d8eb45938b6b5ccf2a55a21750ae0f96010b100d4b23f6a1cdf'
        require(digest(ordinary(helper,1024*1024))==seal,'host owner source changed')
        require(self.host_store.resolve(strict=True)==self.host_store and
                not self.host_store.is_relative_to(self.repo),'unprotected host store')
        proc=subprocess.run([sys.executable,'-I','-B',str(helper),'--store',str(self.host_store),
                             'lookup','--host-id','claude','--host-session-id',self.session],
                            cwd=self.repo,capture_output=True,timeout=30)
        require(proc.returncode==0 and not proc.stderr,'host owner unavailable')
        proof=json.loads(proc.stdout)
        expected=dict(host_id='claude',host_session_id=self.session,status='ACTIVE',
                      controller_id=graph['binding']['controller'],claim_id=graph['binding']['claim'],
                      applicable_continuity_generation=graph['binding']['epoch'],
                      applicable_continuity_receipt=graph['binding']['receipt'],explicit_run_root=str(self.run),
                      repository_identity=str(self.repo),worktree_identity=str(self.repo),
                      git_common_directory_identity=str(self.repo/'.git'))
        binding=proof.get('binding',{})
        require(proof.get('status')=='BOUND' and all(binding.get(k)==v for k,v in expected.items())
                and binding['controller_id']==self.session,'foreign host/controller/claim/epoch')
        return binding

    def selection(self):
        """Receiver-owned, run-scoped queue. Only its registered successor may act."""
        graph=self._current()
        require(self.ledger.resolve(strict=True)==self.ledger,'aliased receipt directory')
        issued=json.loads(ordinary(self.ledger/'dispatch.json',256*1024))
        require(issued==dict(binding=self.host_binding,dispatch=self.dispatch,run=str(self.run)),
                'native queue issue binding differs')
        outcomes={}
        for stage in ('accepted','compared','written'):
            path=self.ledger/(stage+'.json')
            if not path.exists():
                break
            packet=json.loads(ordinary(path,256*1024))
            row=packet['record']
            require(hmac.compare_digest(packet['tag'],hmac.digest(self._signer,encoded(row),'sha256').hex()),
                    'unissued native completion')
            require(row['graph']==graph['digest'] and row['dispatch']==self.dispatch['dispatch_id']
                    and row['stage']==stage,'foreign native completion')
            expected={'accepted':set(self.operands)|{self.join},'compared':{self.reconcile_node},
                      'written':{self.manifest_node}}[stage]
            require(set(row['members'])==expected,'completion scope mismatch')
            outcomes.update({n:dict(status='PASS',digest=v) for n,v in row['members'].items()})
        if not outcomes:
            return copy.deepcopy(self.dispatch)
        return self.compiler.derive_completion_frontier_v1(graph,outcomes)

    def _settle(self,stage,members):
        record=dict(stage=stage,graph=self.graph['digest'],dispatch=self.dispatch['dispatch_id'],members=members)
        keep(self.ledger/(stage+'.json'),encoded(dict(record=record,
             tag=hmac.digest(self._signer,encoded(record),'sha256').hex())))
        return self.selection()

    def _acquire(self):
        graph = self.compiler.read_native_run_v1(str(self.run), str(self.repo))
        require(graph['binding']['acquisition'] == 'NATIVE_CONTINUITY_VERIFIED', 'native controller unavailable')
        return graph

    def _current(self):
        graph = self._acquire()
        require(graph['digest'] == self.graph['digest'] and graph['binding'] == self.graph['binding'],
                'stale graph or continuity generation')
        require(self._host(graph)==self.host_binding,'host binding changed')
        return graph

    def _perform(self, index, name):
        request = dict(self.operands[name], node=name, dispatch=self.dispatch['dispatch_id'],
                       generation=self.graph['digest'], input_digest=self.dispatch['inputs'][name])
        target = self.custody / ('worker-%02d' % index)
        keep(target.with_suffix('.request'), encoded(request))
        with subprocess.Popen([sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--worker'],
                              cwd=self.custody, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as proc:
            try:
                stdout, stderr = proc.communicate(encoded(request), timeout=120)
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()
                keep(target.with_suffix('.stdout'), stdout)
                keep(target.with_suffix('.stderr'), stderr)
                raise
        keep(target.with_suffix('.stdout'),stdout)
        keep(target.with_suffix('.stderr'),stderr)
        require(proc.returncode == 0 and not stderr, 'worker failed')
        original = json.loads(stdout)
        require(original['pid'] == proc.pid and original['node'] == name
                and original['request'] == digest(encoded(request)), 'foreign worker outcome')
        receipt = dict(schema='implementaudit.work-result.v1', node=name, dispatch_id=request['dispatch'],
                       graph_digest=request['generation'], input_digest=request['input_digest'], status='PASS',
                       terminal=True, exit_code=proc.returncode, evidence_digest=digest(stdout),
                       independence_key=name, scope=[name])
        return original, receipt

    def start(self):
        with self.lock:
            require(self.phase == 'READY', 'dispatch already attempted')
            self._current()
            # mkdir claims the one durable slot before starting any process.
            self.ledger.mkdir(mode=0o700,exist_ok=False)
            keep(self.ledger/'dispatch.json',encoded(dict(binding=self.host_binding,dispatch=self.dispatch,
                 run=str(self.run))))
            self.phase = 'DISPATCHED'
            self.pool = ThreadPoolExecutor(max_workers=len(self.operands))
            self.jobs = {name:self.pool.submit(self._perform,i,name)
                         for i,name in enumerate(sorted(self.operands))}
            # Normally both workers are in flight here. Preserve the observation
            # time even if a fast worker has already exited.
            stamp = time.monotonic_ns()
            pending = self.compiler.reconcile_native_results_v1(
                self.graph, self.graph, self.dispatch, [], self.join)
            keep(self.custody/'initial-join.json', encoded(dict(at=stamp, verdict=pending,
                 frontier=self.dispatch['selected'], manifest_exists=os.path.lexists(self.manifest))))
            self.thread = threading.Thread(target=self._observe, daemon=False)
            self.thread.start()
            return copy.deepcopy(self.dispatch)

    def _observe(self):
        by_job = {future:name for name,future in self.jobs.items()}
        for index, future in enumerate(as_completed(by_job)):
            stamp = time.monotonic_ns()
            name = by_job[future]
            try:
                original, row = future.result()
            except Exception as error:
                with self.lock:
                    self.phase = 'FAILED'
                    keep(self.custody/('failure-%02d.json'%index),encoded(dict(node=name,error=str(error))))
                return
            with self.lock:
                self.results[name] = original
                self.capabilities[digest(encoded(row))] = row
                missing = sorted(set(self.operands) - self.results.keys())
                pending_jobs = sorted(n for n,j in self.jobs.items() if not j.done())
                result = self.compiler.reconcile_native_results_v1(self.graph,self.graph,self.dispatch,
                            list(self.capabilities.values()),self.join)
                keep(self.custody/('arrival-%02d.json'%index),encoded(dict(node=name,at=stamp,
                     missing=missing,unsettled_jobs=pending_jobs,verdict=result)))
        # Timing of an unfinished subprocess is checked against its own final
        # timestamps by the independent receiver. A missing delivery alone is weaker.

    def candidates(self):
        with self.lock:
            return copy.deepcopy(self.capabilities)

    def accept(self, rows):
        with self.lock:
            require(self.phase == 'DISPATCHED', 'cohort no longer open')
            current=self._current()
            prior=dict(self.accepted)
            require(type(rows) is list, 'result array required')
            combined=list(prior.values())+rows
            verdict=self.compiler.reconcile_native_results_v1(self.graph,current,self.dispatch,combined,self.join)
            for r in rows:
                require(self.capabilities.get(digest(encoded(r)))==r,'result not issued by this worker owner')
            require(verdict['status'] in ('PENDING','SATISFIED_AT_DECLARED_RESULT_CONTRACT'),'JOIN not successful')
            staged={r['node']:copy.deepcopy(r) for r in combined}
            if verdict['status']=='PENDING':
                self.accepted=staged
                return dict(status='PENDING',missing=verdict['missing'],frontier=self.dispatch['selected'])
            require(set(staged)==set(self.operands),'incomplete acceptance')
            receipt=dict(dispatch=self.dispatch['dispatch_id'],graph=current['digest'],join=self.join,
                         members={n:digest(encoded(r)) for n,r in staged.items()})
            self.phase='SETTLING'
            keep(self.custody/'accepted-join.json',encoded(receipt))
            frontier=self._settle('accepted',dict(receipt['members'], **{self.join:digest(encoded(receipt))}))
            require(self.reconcile_node in frontier['selected'],'comparison not newly eligible')
            self.accepted,self.new_frontier,self.phase=staged,frontier,'JOINED'
            return dict(status='SATISFIED',join=digest(encoded(receipt)),frontier=copy.deepcopy(frontier))

    def compare(self,frontier_id):
        with self.lock:
            frontier=self.selection()
            require(self.phase=='JOINED' and frontier['dispatch_id']==frontier_id
                    and self.reconcile_node in frontier['selected'],'unissued comparison')
            roles={v['format']:self.results[n]['refs'] for n,v in self.operands.items()}
            a,b=roles['inventory'],roles['bundle']
            table=[dict(ref=r,inventory=a.get(r),bundle=b.get(r),classification=
                       'bundle_only' if r not in a else 'inventory_only' if r not in b else
                       'match' if a[r]==b[r] else 'different') for r in sorted(a.keys()|b.keys())]
            self.body=encoded(dict(join=self.join,inputs={n:dict(spec,bytes=self.results[n]['size'])
                for n,spec in self.operands.items()},ref_counts={k:len(v) for k,v in roles.items()},
                classes={k:sum(r['classification']==k for r in table)
                         for k in ('match','different','bundle_only','inventory_only')},rows=table))
            self.phase='COMPARING'
            keep(self.custody/'comparison.json',self.body)
            frontier=self._settle('compared',{self.reconcile_node:digest(self.body)})
            require(self.manifest_node in frontier['selected'],'manifest not newly eligible')
            self.phase='COMPARED'
            return frontier

    def write_manifest(self, frontier_id):
        with self.lock:
            require(self.phase=='COMPARED','no accepted comparison')
            frontier=self.selection()
            require(frontier['dispatch_id']==frontier_id and self.manifest_node in frontier['selected'],
                    'unissued manifest frontier')
            require(self.manifest.parent.resolve(strict=True)==self.run and not os.path.lexists(self.manifest),
                    'scratch destination no longer available')
            self.phase='WRITE_OUTCOME_UNCERTAIN'
            keep(self.ledger/'write-intent.json',encoded(dict(path=str(self.manifest),sha256=digest(self.body))))
            keep(self.manifest,self.body)
            require(ordinary(self.manifest,16*1024*1024)==self.body,'effect readback failed')
            frontier=self._settle('written',{self.manifest_node:digest(self.body)})
            require(self.verify_node in frontier['selected'],'readback not newly eligible')
            self.phase='WRITTEN'
            return dict(sha256=digest(self.body),bytes=len(self.body),frontier=frontier)

    def verify_manifest(self, frontier_id):
        with self.lock:
            frontier=self.selection()
            require(self.phase=='WRITTEN' and frontier['dispatch_id']==frontier_id
                    and self.verify_node in frontier['selected'],'readback consumer not eligible')
            written=json.loads(ordinary(self.ledger/'written.json',256*1024))
            record=written['record']
            require(hmac.compare_digest(written['tag'],hmac.digest(self._signer,encoded(record),'sha256').hex()),
                    'unissued write receipt')
            expected=record['members'][self.manifest_node]
            body=json.loads(self.body)
            self.phase='VERIFYING'
            # A new child independently reads both original operands and the
            # actual manifest. It cannot accept results or write the effect.
            args=dict(manifest=str(self.manifest),operands=self.operands,join=self.join,sha256=expected)
            proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--verify'],
                 input=encoded(args),cwd=self.custody,capture_output=True,timeout=120)
            keep(self.custody/'verification.stdout',proc.stdout)
            keep(self.custody/'verification.stderr',proc.stderr)
            require(proc.returncode==0 and not proc.stderr,'manifest comparison refused')
            decision=json.loads(proc.stdout)
            require(decision==dict(status='VERIFIED',manifest=expected,rows=len(body['rows'])),
                    'wrong readback identity')
            self._current()
            require(digest(ordinary(self.manifest,16*1024*1024))==expected,'verified manifest changed')
            keep(self.ledger/'verified.json',encoded(dict(frontier=frontier_id,decision=decision,
                 source=self.verify_node,graph=self.graph['digest'])))
            self.phase='VERIFIED'
            return decision

    def close(self):
        if hasattr(self,'thread'):
            self.thread.join()
        if self.pool:
            self.pool.shutdown(wait=True)


if __name__=='__main__' and sys.argv[1:]==['--worker']:
    print(encoded(worker(json.loads(sys.stdin.buffer.read(16384)))).decode())

if __name__=='__main__' and sys.argv[1:]==['--verify']:
    request=json.loads(sys.stdin.buffer.read(16384))
    raw=ordinary(Path(request['manifest']),16*1024*1024)
    require(digest(raw)==request['sha256'],'raw manifest differs from accepted write')
    body=json.loads(raw)
    require(set(body)=={'join','inputs','ref_counts','classes','rows'} and body['join']==request['join']
            and encoded(body)==raw and set(body['inputs'])==set(request['operands']),'manifest schema mismatch')
    populations={}
    for n,spec in request['operands'].items():
        observed=worker(dict(spec,node=n))
        require(body['inputs'][n]==dict(spec,bytes=observed['size']),'wrong operand identity')
        populations[spec['format']]=observed['refs']
    a,b=populations['inventory'],populations['bundle']
    require(body['ref_counts']==dict(inventory=len(a),bundle=len(b)),'count mismatch')
    require([r['ref'] for r in body['rows']]==sorted(set(a)|set(b)),'wrong ref population')
    counts=dict(match=0,different=0,bundle_only=0,inventory_only=0)
    for row in body['rows']:
        name=row['ref']
        pair=a.get(name),b.get(name)
        require(pair==(row['inventory'],row['bundle']),'wrong ref pair')
        cls=('bundle_only' if pair[0] is None else 'inventory_only' if pair[1] is None else
             'different' if pair[0]!=pair[1] else 'match')
        require(row['classification']==cls,'wrong class')
        counts[cls]+=1
    require(counts==body['classes'],'wrong class counts')
    print(encoded(dict(status='VERIFIED',manifest=digest(raw),rows=len(body['rows']))).decode())
