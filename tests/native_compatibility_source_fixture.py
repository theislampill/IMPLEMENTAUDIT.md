"""Exact 97c075fa test context, received from local Git objects only.

This is a test input transport. It supplies no production fallback or authority.
Call prime before a test installs its no-subprocess fence.
"""
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import stat
import subprocess

COMMIT = '97c075fac3f28d7056f851ce01fb611369a1f84f'
TREE = 'd41263cd5284ed174274ff8a297daf93fba0e95d'
MEMBERS = {'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json': {'bytes': 8294, 'sha256': '99d9dee2640d136e99d86b7bccc312701c5e922e7951cc33c6161a26a253d11f', 'mode': 420, 'git_blob': '6afee7da10bc42be160f93ac336bf72c2a1ff469'}, 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json': {'bytes': 9743, 'sha256': 'fcce82e71d9a3c0157404634901721522fb3587329a365441c0fcf3d30319f70', 'mode': 420, 'git_blob': 'ef6d89a2cfb7acb05914a255257ec71c2ccfdd56'}, 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json': {'bytes': 9783, 'sha256': '76c3dd9b867ec273d67b43c0e5b5de48dec21a0a8ba9dc8758f1e9978fbe568f', 'mode': 420, 'git_blob': 'f6162d78ae60c3181ae6377641faccb8ef0baf5b'}, 'scripts/load-work-graph-c5-executor.py': {'bytes': 115756, 'sha256': '2cd49419f8831663e8cf02603360db965a7e328bee1ac62034b57f1bf5f57bf5', 'mode': 420, 'git_blob': '7465d85d2c79a5b8efd705c45c98b80974499f45'}, 'scripts/operational-evidence.py': {'bytes': 457239, 'sha256': 'd6bce82752917ee44569e28d0e9747f1d48547ef41af07869685d0edc87027a0', 'mode': 493, 'git_blob': '7c0b4543dd9d51be61675375a0475c16038fe05e'}, 'scripts/operational_query_policy.py': {'bytes': 208178, 'sha256': '709b8899c0348ac765331f20a56f3e0622d581f5586e3739c5b91cc1a5977ac2', 'mode': 493, 'git_blob': '57c1983ac91be6686524b4a421d65cb051a22692'}, 'scripts/qualify-work-graph-c5-setup.py': {'bytes': 97300, 'sha256': '318fc32a520ac1021dea2b0bed4752b50781289aa74431f4107392b61be20869', 'mode': 493, 'git_blob': '69405e3843c8c7b3716ba1bbf78428c37c51e8c7'}, 'scripts/qualify-work-graph-finite-leaf.py': {'bytes': 290144, 'sha256': 'f5a1d7559686bff9cb0ffe706051b99a24f2de1d0cf873e1f774456773645305', 'mode': 420, 'git_blob': '64da3aafcb25db1f3a98e1baf6be77cea61a847b'}, 'scripts/qualify-work-graph-prefix.py': {'bytes': 54950, 'sha256': '9390df7ae1f02ca467fa6c5696c6df69ed452a99e999616d575c62e1fc19b0a4', 'mode': 420, 'git_blob': 'd67d387dee1f0c13d2074c87459b6e414bdc2e18'}, 'scripts/qualify-work-graph-verifier.py': {'bytes': 279440, 'sha256': 'b5a3fb17b1be72ead4168d965403d93a1127c2367a7c54876cc89bebe6c760e0', 'mode': 420, 'git_blob': '5e0dd03cada93b709a3691dcfee9f24aed5e2d5b'}, 'scripts/repro-event-capture.py': {'bytes': 87416, 'sha256': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'mode': 420, 'git_blob': 'e8e8c3a06d747b410d3f6a7d4adce71649592969'}, 'scripts/verify-package.sh': {'bytes': 44184, 'sha256': 'ea132140d64d2714f5a54356c4b79cd05dd2b32017c38cd2307115adc7ec6978', 'mode': 493, 'git_blob': 'cc4d076f4874e93f478db97675555cc373929540'}, 'scripts/work-graph-c5-executor.py': {'bytes': 83099, 'sha256': 'd9b9ad23eefaa62bb273970232dc5669ab40d465c6f9d5bf5f83b7048e8df1d8', 'mode': 420, 'git_blob': '41a71377614edad7a2977a884e765b7345fcf9ef'}, 'scripts/work-graph-c5-inputs.py': {'bytes': 21275, 'sha256': '2befafe8c933467bd6dffbe2d4d27b09b4d6e3b52cab3e1ce680ac061a49310a', 'mode': 420, 'git_blob': '347f9631d15ffbe06f1d0e7c07707e7cfb5a0a80'}, 'scripts/work-graph-c5-live-gate.py': {'bytes': 40531, 'sha256': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'mode': 420, 'git_blob': 'f7aacbf81b9c61694ee5df20bd9a6440dafa4702'}, 'scripts/work-graph-c5-provider-inputs.py': {'bytes': 24898, 'sha256': 'e6cb523c3ce2f59fcdb2a1ed90db75d987ca59456dc423d82aceeeaff01d594f', 'mode': 420, 'git_blob': '13447cfb385e2b06822c5787f335161566355803'}, 'scripts/work-graph-completion.py': {'bytes': 33317, 'sha256': '8bd3a8db727180a6abb3867023700be67b80b7f43a4b1c43fdf8fe5f33931672', 'mode': 420, 'git_blob': '544166398394536b87d728ae7b2cd7dcfb450c41'}, 'scripts/work-graph-continuity-transport.py': {'bytes': 128270, 'sha256': '67a8c8117b51d3586a88cf2ea8667125d795eb8f986e6d077e29d27c3633c353', 'mode': 420, 'git_blob': '8cc0a92fe67dadba52c4a342373f2e13ec9ebaee'}, 'skills/implementaudit/scripts/canonical_custody.py': {'bytes': 40297, 'sha256': 'd79a56bfaa5feccae916e1c4c061e5f379f222ff09acf81be3c52497ac4babe3', 'mode': 493, 'git_blob': 'c93b4bf9a193d1d1be3f20f852016da046c273f3'}, 'skills/implementaudit/scripts/canonical_hot_projection.py': {'bytes': 144697, 'sha256': '0eca9d1d9e857c2a564fb49c5ed03788e624abb2fbdad19e28246c6e8c2c1b86', 'mode': 493, 'git_blob': '79ec1b29d20d433080205f533cac0b5ba120de1a'}, 'skills/implementaudit/scripts/canonical_rotation_inputs.py': {'bytes': 66829, 'sha256': '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 'mode': 420, 'git_blob': '3c7ab3082bc8016e245f6f5028aa599dede9e5c7'}, 'skills/implementaudit/scripts/claim-run-rotation.py': {'bytes': 403301, 'sha256': '899369d4510b163b3b3d8d45ebdd750101ba7ecebe9793cce79f748ac411eec4', 'mode': 420, 'git_blob': 'cf766a77613fa72b2d529dab76e8bea672a3105d'}, 'skills/implementaudit/scripts/claim-run.sh': {'bytes': 31252, 'sha256': 'e420b47fd4a377b48177227531ef8d81d465194cae024efa7496817becb479ab', 'mode': 420, 'git_blob': '890b04d448db8882d26a36133fbbfe9d27df4cf4'}, 'skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262316, 'sha256': '3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9', 'mode': 493, 'git_blob': '32f9d7361c455ec22965430f77aa92b04e49e0e9'}, 'skills/implementaudit/scripts/read-canonical-pair.py': {'bytes': 33954, 'sha256': '0b7f541fe8950cff7706a9fa7082fe5177700c5a92d8d5d4a019107dbcbbbedb', 'mode': 493, 'git_blob': '5d069561d3377bf88b65eaeef1f638d2e6a91c12'}, 'skills/implementaudit/scripts/rotate-canonical-state.py': {'bytes': 179259, 'sha256': '34a665ceaa3984b19946caaafae82eda67987eb6f75c69d0ad093f3da300105d', 'mode': 493, 'git_blob': '3b07682708618ff0257157964e0c34a0beae50a3'}, 'skills/implementaudit/scripts/validate-run-root.sh': {'bytes': 128888, 'sha256': 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 'mode': 420, 'git_blob': 'be91a7a7adcda3a4a96709f691f36cf3c55a9ea5'}, 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262316, 'sha256': 'b9eaddc4832a6b08f3b85d551bd13e57c52a1e0f20e189fb028d980ca2edc8be', 'mode': 420, 'git_blob': 'f4910803d0fa61bbdbbdbf69b2aebee7b2ada51c'}, 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py': {'bytes': 411261, 'sha256': '8101a2a2fd68059ca4bf1e04e9c486e402c4fea2a129d673dd11773a56e347cf', 'mode': 493, 'git_blob': 'c5932230f3e475e5dbb593d6534826cc39c8a380'}, 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py': {'bytes': 5191, 'sha256': 'ea69123930803e428630b51565b6c7f58d079262f3feda34d95c31f0fdd6375f', 'mode': 493, 'git_blob': 'cc7cf0eca3ea04702178327a564ec06e12b61d10'}, 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262082, 'sha256': 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b', 'mode': 420, 'git_blob': 'cb19382cfd524f134fc0d5059609c6cbf740b3d6'}, 'test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262017, 'sha256': '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8', 'mode': 420, 'git_blob': 'e647d011133d6d2419f45aeeafb2fea7dbd9aef8'}, 'test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py': {'bytes': 109268, 'sha256': '7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182', 'mode': 420, 'git_blob': '928f8967e27ead7680903b5540dc158bfd2f6bf8'}}
GROUPS = {'composite': ['scripts/operational-evidence.py', 'scripts/operational_query_policy.py', 'scripts/work-graph-continuity-transport.py', 'skills/implementaudit/scripts/canonical_custody.py', 'skills/implementaudit/scripts/canonical_hot_projection.py', 'skills/implementaudit/scripts/canonical_rotation_inputs.py', 'skills/implementaudit/scripts/claim-run-rotation.py', 'skills/implementaudit/scripts/claim-run.sh', 'skills/implementaudit/scripts/compile-work-graph.py', 'skills/implementaudit/scripts/read-canonical-pair.py', 'skills/implementaudit/scripts/rotate-canonical-state.py', 'skills/implementaudit/scripts/validate-run-root.sh', 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py', 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py', 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py'], 'c5': ['fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json', 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json', 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json', 'scripts/load-work-graph-c5-executor.py', 'scripts/qualify-work-graph-c5-setup.py', 'scripts/qualify-work-graph-finite-leaf.py', 'scripts/qualify-work-graph-prefix.py', 'scripts/qualify-work-graph-verifier.py', 'scripts/repro-event-capture.py', 'scripts/verify-package.sh', 'scripts/work-graph-c5-executor.py', 'scripts/work-graph-c5-inputs.py', 'scripts/work-graph-c5-live-gate.py', 'scripts/work-graph-c5-provider-inputs.py', 'scripts/work-graph-completion.py', 'skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py']}
FILE_LIMIT = 1024 * 1024
TOTAL_LIMIT = 8 * FILE_LIMIT


@lru_cache(maxsize=1)
def prime(root):
    root = Path(root).resolve(strict=True)
    command = ['git', '--no-replace-objects', '-C', str(root)]
    environment = {**os.environ, 'GIT_ALLOW_PROTOCOL': '', 'GIT_NO_LAZY_FETCH': '1',
                   'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull}
    def git(*args, data=None):
        return subprocess.run(command + list(args), input=data, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=True).stdout
    if git('rev-parse', COMMIT + '^{tree}').strip().decode() != TREE:
        raise ValueError('retained compatibility fixture commit/tree differs')
    observed = {}
    for row in git('ls-tree', '-rz', COMMIT, '--', *sorted(MEMBERS)).split(b'\0'):
        if row:
            header, name = row.split(b'\t', 1)
            mode, kind, oid = header.split()
            if kind != b'blob' or mode not in (b'100644', b'100755'):
                raise ValueError('retained compatibility fixture is not an ordinary Git blob')
            observed[name.decode()] = (int(mode[-3:], 8), oid.decode())
    if observed != {name: (row['mode'], row['git_blob']) for name, row in MEMBERS.items()}:
        raise ValueError('retained compatibility fixture exact path population differs')
    names = sorted(MEMBERS)
    raw = git('cat-file', '--batch', data=''.join(MEMBERS[name]['git_blob'] + '\n' for name in names).encode())
    offset, total, files = 0, 0, {}
    for name in names:
        end = raw.index(b'\n', offset)
        oid, kind, count = raw[offset:end].split()
        count = int(count)
        body = raw[end + 1:end + 1 + count]
        row = MEMBERS[name]
        if (kind != b'blob' or oid.decode() != row['git_blob'] or count != row['bytes']
                or not 0 < count <= FILE_LIMIT or len(body) != count
                or hashlib.sha256(body).hexdigest() != row['sha256']
                or hashlib.sha1(f'blob {count}\0'.encode() + body).hexdigest() != row['git_blob']):
            raise ValueError('retained compatibility fixture source differs: ' + name)
        total += count
        if total > TOTAL_LIMIT:
            raise ValueError('retained compatibility fixture exceeds its fixed test bound')
        files[name] = body, row['mode']
        offset = end + 1 + count + 1
    if offset != len(raw):
        raise ValueError('retained compatibility fixture has trailing object data')
    return files


def materialize(root, destination, group):
    if group not in GROUPS:
        raise ValueError('unknown retained compatibility fixture group')
    files = prime(Path(root).resolve(strict=True))
    destination = Path(destination)
    for name in GROUPS[group]:
        raw, mode = files[name]
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        path.chmod(mode)
        if path.read_bytes() != raw or (os.name != 'nt' and stat.S_IMODE(path.stat().st_mode) != mode):
            raise ValueError('retained compatibility fixture readback differs')
    return destination
