"""Exact 77dd1286 test context, received from local Git objects only.

This is a test input transport. It supplies no production fallback or authority.
Prime each importing module's own cache before its no-subprocess fence.
"""
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import stat
import subprocess

COMMIT = '77dd128646533a0c40fa29009cec5926b3e250c2'
TREE = '7c6206fc00e3e5fd48f0e1be47b32953cdcf4504'
MEMBERS = {'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-native-compatibility-python312.json': {'bytes': 8358, 'sha256': '808a3b91c3cee7f61faa6d3c73e41e11ee45430fc9c86a6437d6c32961aea5ba', 'mode': 420, 'git_blob': '7b8ac20af1745cbde92f9244ceba102ba736cb93'}, 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json': {'bytes': 8294, 'sha256': '99d9dee2640d136e99d86b7bccc312701c5e922e7951cc33c6161a26a253d11f', 'mode': 420, 'git_blob': '6afee7da10bc42be160f93ac336bf72c2a1ff469'}, 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-native-compatibility-execution-profile.json': {'bytes': 9749, 'sha256': '8295f66815ee33927487b9fc5d9b7bba076f135b30d8543f021c6c19f079bb98', 'mode': 420, 'git_blob': '5534fd4821a08af931b7befe4b730a5dfda59621'}, 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json': {'bytes': 9743, 'sha256': 'fcce82e71d9a3c0157404634901721522fb3587329a365441c0fcf3d30319f70', 'mode': 420, 'git_blob': 'ef6d89a2cfb7acb05914a255257ec71c2ccfdd56'}, 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json': {'bytes': 9783, 'sha256': '76c3dd9b867ec273d67b43c0e5b5de48dec21a0a8ba9dc8758f1e9978fbe568f', 'mode': 420, 'git_blob': 'f6162d78ae60c3181ae6377641faccb8ef0baf5b'}, 'scripts/load-work-graph-c5-executor.py': {'bytes': 118102, 'sha256': '8a8540b7fbbbb1ea250195f59745aa38de36b9fc00388a04130896f65fac4510', 'mode': 420, 'git_blob': '077ead470ae4d884b350e63385ec184173ed0a9f'}, 'scripts/native-join-completion.py': {'bytes': 25579, 'sha256': '43e772243b6106d363245786cd96d671e15e6d02e38ecb23e489351f5ec78866', 'mode': 420, 'git_blob': 'bf8eded52e3fba250854f2cbc8caa682f4064201'}, 'scripts/operational-evidence.py': {'bytes': 458409, 'sha256': 'fa17089a471c337740c130d3df5ff153d5dd158526e1d3943f68966169272053', 'mode': 493, 'git_blob': 'e1356418e15dbd54dde3296c8f02d51052300da6'}, 'scripts/operational_query_policy.py': {'bytes': 208178, 'sha256': '709b8899c0348ac765331f20a56f3e0622d581f5586e3739c5b91cc1a5977ac2', 'mode': 493, 'git_blob': '57c1983ac91be6686524b4a421d65cb051a22692'}, 'scripts/package-contract.py': {'bytes': 55293, 'sha256': '4f6e778ae07eb26736d97bc5da7ba742ec0d745da70952458ca992ba3b309226', 'mode': 493, 'git_blob': '051a9febf4a062b4fa572605613ac345d7f769cc'}, 'scripts/qualify-work-graph-c5-setup.py': {'bytes': 97721, 'sha256': '5750a1b3ab5acecd6c9daa4f9a678c5a98874d805d279483953f88743c7a64c0', 'mode': 493, 'git_blob': 'cd6b6e369b3a5f0b63c0448b4f46ba08228d8a4b'}, 'scripts/qualify-work-graph-finite-leaf.py': {'bytes': 290144, 'sha256': 'f5a1d7559686bff9cb0ffe706051b99a24f2de1d0cf873e1f774456773645305', 'mode': 420, 'git_blob': '64da3aafcb25db1f3a98e1baf6be77cea61a847b'}, 'scripts/qualify-work-graph-prefix.py': {'bytes': 54950, 'sha256': '9390df7ae1f02ca467fa6c5696c6df69ed452a99e999616d575c62e1fc19b0a4', 'mode': 420, 'git_blob': 'd67d387dee1f0c13d2074c87459b6e414bdc2e18'}, 'scripts/qualify-work-graph-verifier.py': {'bytes': 279440, 'sha256': 'b5a3fb17b1be72ead4168d965403d93a1127c2367a7c54876cc89bebe6c760e0', 'mode': 420, 'git_blob': '5e0dd03cada93b709a3691dcfee9f24aed5e2d5b'}, 'scripts/repro-event-capture.py': {'bytes': 87416, 'sha256': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'mode': 420, 'git_blob': 'e8e8c3a06d747b410d3f6a7d4adce71649592969'}, 'scripts/verify-package.sh': {'bytes': 44184, 'sha256': 'ea132140d64d2714f5a54356c4b79cd05dd2b32017c38cd2307115adc7ec6978', 'mode': 493, 'git_blob': 'cc4d076f4874e93f478db97675555cc373929540'}, 'scripts/work-graph-c5-executor.py': {'bytes': 83099, 'sha256': 'd9b9ad23eefaa62bb273970232dc5669ab40d465c6f9d5bf5f83b7048e8df1d8', 'mode': 420, 'git_blob': '41a71377614edad7a2977a884e765b7345fcf9ef'}, 'scripts/work-graph-c5-inputs.py': {'bytes': 21275, 'sha256': '2befafe8c933467bd6dffbe2d4d27b09b4d6e3b52cab3e1ce680ac061a49310a', 'mode': 420, 'git_blob': '347f9631d15ffbe06f1d0e7c07707e7cfb5a0a80'}, 'scripts/work-graph-c5-live-gate.py': {'bytes': 40531, 'sha256': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'mode': 420, 'git_blob': 'f7aacbf81b9c61694ee5df20bd9a6440dafa4702'}, 'scripts/work-graph-c5-provider-inputs.py': {'bytes': 24898, 'sha256': 'e6cb523c3ce2f59fcdb2a1ed90db75d987ca59456dc423d82aceeeaff01d594f', 'mode': 420, 'git_blob': '13447cfb385e2b06822c5787f335161566355803'}, 'scripts/work-graph-completion.py': {'bytes': 33317, 'sha256': '8bd3a8db727180a6abb3867023700be67b80b7f43a4b1c43fdf8fe5f33931672', 'mode': 420, 'git_blob': '544166398394536b87d728ae7b2cd7dcfb450c41'}, 'scripts/work-graph-continuity-transport.py': {'bytes': 129419, 'sha256': '82b1b47d913a228ecdbd3a6f208da72bedba03642e6a34a4218db4a74f1a2cb7', 'mode': 420, 'git_blob': 'eb94f28b2fd9c804daf3025f2c561c0f0cbe3be5'}, 'skills/implementaudit/scripts/canonical_custody.py': {'bytes': 40297, 'sha256': 'd79a56bfaa5feccae916e1c4c061e5f379f222ff09acf81be3c52497ac4babe3', 'mode': 493, 'git_blob': 'c93b4bf9a193d1d1be3f20f852016da046c273f3'}, 'skills/implementaudit/scripts/canonical_hot_projection.py': {'bytes': 144697, 'sha256': '0eca9d1d9e857c2a564fb49c5ed03788e624abb2fbdad19e28246c6e8c2c1b86', 'mode': 493, 'git_blob': '79ec1b29d20d433080205f533cac0b5ba120de1a'}, 'skills/implementaudit/scripts/canonical_rotation_inputs.py': {'bytes': 66829, 'sha256': '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 'mode': 420, 'git_blob': '3c7ab3082bc8016e245f6f5028aa599dede9e5c7'}, 'skills/implementaudit/scripts/claim-run-rotation.py': {'bytes': 405102, 'sha256': '7b17ec56a4471b95a57a1c3f0fb4e746dd1c8e00a1bd850263c6cd6abffceb8a', 'mode': 420, 'git_blob': 'ce901563cbcd433648b5d21a9c2e088387f57dcf'}, 'skills/implementaudit/scripts/claim-run.sh': {'bytes': 31252, 'sha256': 'ed73a5ecce6ecf7083580e369f320c1306e496df3ef1375165380a7c2252b7c3', 'mode': 420, 'git_blob': '8bd49ce36c91e291ade01e378e8a9f65dde5bb00'}, 'skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262495, 'sha256': 'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05', 'mode': 493, 'git_blob': 'ea902215904241b7eaef9f12625b75fd2d17a083'}, 'skills/implementaudit/scripts/read-canonical-pair.py': {'bytes': 33954, 'sha256': '0b7f541fe8950cff7706a9fa7082fe5177700c5a92d8d5d4a019107dbcbbbedb', 'mode': 493, 'git_blob': '5d069561d3377bf88b65eaeef1f638d2e6a91c12'}, 'skills/implementaudit/scripts/rotate-canonical-state.py': {'bytes': 179259, 'sha256': '34a665ceaa3984b19946caaafae82eda67987eb6f75c69d0ad093f3da300105d', 'mode': 493, 'git_blob': '3b07682708618ff0257157964e0c34a0beae50a3'}, 'skills/implementaudit/scripts/validate-run-root.sh': {'bytes': 128888, 'sha256': 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 'mode': 420, 'git_blob': 'be91a7a7adcda3a4a96709f691f36cf3c55a9ea5'}, 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262495, 'sha256': 'ffa052928da8b0ac1590ae4320cf3b008e2bfeb5ada858ed49d87810ec6f3c26', 'mode': 420, 'git_blob': 'c69b15e883d112f46b571d9a6123e5250f0d2b62'}, 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py': {'bytes': 411503, 'sha256': '2b052c202de30a23c0d68b005860322b78733eeb53bacdc75b038b5fd044a354', 'mode': 493, 'git_blob': '7d06a147623bfa58136110e2cd49ef6f04b80844'}, 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py': {'bytes': 5191, 'sha256': 'ea69123930803e428630b51565b6c7f58d079262f3feda34d95c31f0fdd6375f', 'mode': 493, 'git_blob': 'cc7cf0eca3ea04702178327a564ec06e12b61d10'}, 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262082, 'sha256': 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b', 'mode': 420, 'git_blob': 'cb19382cfd524f134fc0d5059609c6cbf740b3d6'}, 'test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262017, 'sha256': '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8', 'mode': 420, 'git_blob': 'e647d011133d6d2419f45aeeafb2fea7dbd9aef8'}, 'test-support/r5-dg18-native-compatibility-source-history/97c075fa/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262316, 'sha256': '3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9', 'mode': 493, 'git_blob': '32f9d7361c455ec22965430f77aa92b04e49e0e9'}, 'test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py': {'bytes': 109268, 'sha256': '7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182', 'mode': 420, 'git_blob': '928f8967e27ead7680903b5540dc158bfd2f6bf8'}}
GROUPS = {'composite': ['scripts/operational-evidence.py', 'scripts/operational_query_policy.py', 'scripts/work-graph-continuity-transport.py', 'skills/implementaudit/scripts/canonical_custody.py', 'skills/implementaudit/scripts/canonical_hot_projection.py', 'skills/implementaudit/scripts/canonical_rotation_inputs.py', 'skills/implementaudit/scripts/claim-run-rotation.py', 'skills/implementaudit/scripts/claim-run.sh', 'skills/implementaudit/scripts/compile-work-graph.py', 'skills/implementaudit/scripts/read-canonical-pair.py', 'skills/implementaudit/scripts/rotate-canonical-state.py', 'skills/implementaudit/scripts/validate-run-root.sh', 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py', 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py', 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py'], 'c5': ['fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-native-compatibility-python312.json', 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json', 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-native-compatibility-execution-profile.json', 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json', 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json', 'scripts/load-work-graph-c5-executor.py', 'scripts/package-contract.py', 'scripts/qualify-work-graph-c5-setup.py', 'scripts/qualify-work-graph-finite-leaf.py', 'scripts/qualify-work-graph-prefix.py', 'scripts/qualify-work-graph-verifier.py', 'scripts/repro-event-capture.py', 'scripts/verify-package.sh', 'scripts/work-graph-c5-executor.py', 'scripts/work-graph-c5-inputs.py', 'scripts/work-graph-c5-live-gate.py', 'scripts/work-graph-c5-provider-inputs.py', 'scripts/work-graph-completion.py', 'skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-dg18-native-compatibility-source-history/97c075fa/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py'], 'join': ['scripts/native-join-completion.py', 'skills/implementaudit/scripts/compile-work-graph.py', 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py']}
FILE_LIMIT = 1024 * 1024
TOTAL_LIMIT = 8 * FILE_LIMIT
MEMBER_LIMIT = 64


@lru_cache(maxsize=1)
def prime(root):
    root = Path(root).resolve(strict=True)
    if not 0 < len(MEMBERS) <= MEMBER_LIMIT:
        raise ValueError('retained managed-named fixture member bound differs')
    command = ['git', '--no-replace-objects', '-C', str(root)]
    environment = {**os.environ, 'GIT_ALLOW_PROTOCOL': '', 'GIT_NO_LAZY_FETCH': '1',
                   'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                   'GIT_OPTIONAL_LOCKS': '0'}
    def git(*args, data=None):
        return subprocess.run(command + list(args), input=data, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=True).stdout
    if git('rev-parse', COMMIT + '^{tree}').strip().decode() != TREE:
        raise ValueError('retained managed-named fixture commit/tree differs')
    observed = {}
    for row in git('ls-tree', '-rz', COMMIT, '--', *sorted(MEMBERS)).split(b'\0'):
        if row:
            header, name = row.split(b'\t', 1)
            mode, kind, oid = header.split()
            if kind != b'blob' or mode not in (b'100644', b'100755'):
                raise ValueError('retained managed-named fixture is not an ordinary Git blob')
            observed[name.decode()] = (int(mode[-3:], 8), oid.decode())
    if observed != {name: (row['mode'], row['git_blob']) for name, row in MEMBERS.items()}:
        raise ValueError('retained managed-named fixture exact path population differs')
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
            raise ValueError('retained managed-named fixture source differs: ' + name)
        total += count
        if total > TOTAL_LIMIT:
            raise ValueError('retained managed-named fixture exceeds its fixed test bound')
        files[name] = body, row['mode']
        offset = end + 1 + count + 1
    if offset != len(raw):
        raise ValueError('retained managed-named fixture has trailing object data')
    return files


def materialize(root, destination, group):
    if group not in GROUPS:
        raise ValueError('unknown retained managed-named fixture group')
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
            raise ValueError('retained managed-named fixture readback differs')
    return destination
