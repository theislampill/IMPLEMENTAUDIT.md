"""Exact 1d0c448d (unchanged V46 source owners) test context, received from local Git objects only.

This is a test input transport. It supplies no production fallback or authority.
Prime each importing module's own cache before its no-subprocess fence.
"""
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import stat
import subprocess

COMMIT = '1d0c448d99c91b6505af02943e4fbe71bc6296cb'
TREE = 'c2be946f4c117ef806076aaa02622b87dcc0a0fe'
MEMBERS = {'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-native-compatibility-python312.json': {'bytes': 8358, 'sha256': '808a3b91c3cee7f61faa6d3c73e41e11ee45430fc9c86a6437d6c32961aea5ba', 'mode': 420, 'git_blob': '7b8ac20af1745cbde92f9244ceba102ba736cb93'}, 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json': {'bytes': 8294, 'sha256': '99d9dee2640d136e99d86b7bccc312701c5e922e7951cc33c6161a26a253d11f', 'mode': 420, 'git_blob': '6afee7da10bc42be160f93ac336bf72c2a1ff469'}, 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-native-compatibility-execution-profile.json': {'bytes': 9749, 'sha256': '8295f66815ee33927487b9fc5d9b7bba076f135b30d8543f021c6c19f079bb98', 'mode': 420, 'git_blob': '5534fd4821a08af931b7befe4b730a5dfda59621'}, 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json': {'bytes': 9743, 'sha256': 'fcce82e71d9a3c0157404634901721522fb3587329a365441c0fcf3d30319f70', 'mode': 420, 'git_blob': 'ef6d89a2cfb7acb05914a255257ec71c2ccfdd56'}, 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json': {'bytes': 9783, 'sha256': '76c3dd9b867ec273d67b43c0e5b5de48dec21a0a8ba9dc8758f1e9978fbe568f', 'mode': 420, 'git_blob': 'f6162d78ae60c3181ae6377641faccb8ef0baf5b'}, 'scripts/build-release-asset.sh': {'bytes': 37552, 'sha256': '614c9120f17a2bf79fef5dbac3b75eda2580d196596cdf321d277bb5c9a35a9b', 'mode': 493, 'git_blob': 'e8018c02a01ddec87fec643850bfdd23df1de2d1'}, 'scripts/check-package-contract.sh': {'bytes': 448, 'sha256': '3d9a6f36c609ae2731e790f82658fdbab6bbc15f1e8cd20b6fdaced1051d9dfc', 'mode': 493, 'git_blob': 'bd416a140dfa5dec0a8baca4ef9acc4230fd86a4'}, 'scripts/load-work-graph-c5-executor.py': {'bytes': 119478, 'sha256': 'dcd2f13295db0b9d0412bd3d72e81cea882e47cdd2bd42c6fe10d8de739c7ce0', 'mode': 420, 'git_blob': 'f7d373092d0722dc12e1ed81f228563de4291147'}, 'scripts/native-join-completion.py': {'bytes': 25579, 'sha256': '78a961dc4301ebc08a8e1b883444b80a44ae13347b505bf1b8307939fda4b581', 'mode': 420, 'git_blob': 'fff5452d90f22d2d9f5d0ea63dfa5b11413a1bdf'}, 'scripts/operational-evidence.py': {'bytes': 459579, 'sha256': '5fcb530d59c13a4aa8c573af2ed135a7a5bc17b5789d1e1db46d415eb0e66a8d', 'mode': 493, 'git_blob': '3f7932c8c7a847518c190b56021d6b10dee69663'}, 'scripts/operational_query_policy.py': {'bytes': 208178, 'sha256': '709b8899c0348ac765331f20a56f3e0622d581f5586e3739c5b91cc1a5977ac2', 'mode': 493, 'git_blob': '57c1983ac91be6686524b4a421d65cb051a22692'}, 'scripts/package-contract.py': {'bytes': 55293, 'sha256': '4f6e778ae07eb26736d97bc5da7ba742ec0d745da70952458ca992ba3b309226', 'mode': 493, 'git_blob': '051a9febf4a062b4fa572605613ac345d7f769cc'}, 'scripts/qualify-work-graph-c5-setup.py': {'bytes': 98114, 'sha256': '10864988184a59fff74abddd12dff554f8ed355cb03dc8f42286729e739a8f91', 'mode': 493, 'git_blob': '4dc1938ca7710ad49be9aa275110730a7d432c3f'}, 'scripts/qualify-work-graph-finite-leaf.py': {'bytes': 290144, 'sha256': 'f5a1d7559686bff9cb0ffe706051b99a24f2de1d0cf873e1f774456773645305', 'mode': 420, 'git_blob': '64da3aafcb25db1f3a98e1baf6be77cea61a847b'}, 'scripts/qualify-work-graph-prefix.py': {'bytes': 54950, 'sha256': '9390df7ae1f02ca467fa6c5696c6df69ed452a99e999616d575c62e1fc19b0a4', 'mode': 420, 'git_blob': 'd67d387dee1f0c13d2074c87459b6e414bdc2e18'}, 'scripts/qualify-work-graph-verifier.py': {'bytes': 279440, 'sha256': 'b5a3fb17b1be72ead4168d965403d93a1127c2367a7c54876cc89bebe6c760e0', 'mode': 420, 'git_blob': '5e0dd03cada93b709a3691dcfee9f24aed5e2d5b'}, 'scripts/repro-event-capture.py': {'bytes': 87416, 'sha256': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'mode': 420, 'git_blob': 'e8e8c3a06d747b410d3f6a7d4adce71649592969'}, 'scripts/verify-package.sh': {'bytes': 44184, 'sha256': 'ea132140d64d2714f5a54356c4b79cd05dd2b32017c38cd2307115adc7ec6978', 'mode': 493, 'git_blob': 'cc4d076f4874e93f478db97675555cc373929540'}, 'scripts/work-graph-c5-executor.py': {'bytes': 83099, 'sha256': 'd9b9ad23eefaa62bb273970232dc5669ab40d465c6f9d5bf5f83b7048e8df1d8', 'mode': 420, 'git_blob': '41a71377614edad7a2977a884e765b7345fcf9ef'}, 'scripts/work-graph-c5-inputs.py': {'bytes': 21275, 'sha256': '2befafe8c933467bd6dffbe2d4d27b09b4d6e3b52cab3e1ce680ac061a49310a', 'mode': 420, 'git_blob': '347f9631d15ffbe06f1d0e7c07707e7cfb5a0a80'}, 'scripts/work-graph-c5-live-gate.py': {'bytes': 40531, 'sha256': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'mode': 420, 'git_blob': 'f7aacbf81b9c61694ee5df20bd9a6440dafa4702'}, 'scripts/work-graph-c5-provider-inputs.py': {'bytes': 24898, 'sha256': 'e6cb523c3ce2f59fcdb2a1ed90db75d987ca59456dc423d82aceeeaff01d594f', 'mode': 420, 'git_blob': '13447cfb385e2b06822c5787f335161566355803'}, 'scripts/work-graph-completion.py': {'bytes': 33317, 'sha256': '8bd3a8db727180a6abb3867023700be67b80b7f43a4b1c43fdf8fe5f33931672', 'mode': 420, 'git_blob': '544166398394536b87d728ae7b2cd7dcfb450c41'}, 'scripts/work-graph-continuity-transport.py': {'bytes': 130565, 'sha256': 'fdbe9a6677d430bcd573affedca6d98de3a7e0e1ce9bdaca75b870fedc05a877', 'mode': 420, 'git_blob': 'f22ba05f6ee885173d46e907c21b87329cbf35d7'}, 'scripts/write-release-checksums.sh': {'bytes': 2177, 'sha256': '78bc8fa6dccb89626912f5b8dc5211622b8ffe97b24d8d09ea45bb8676c2110e', 'mode': 493, 'git_blob': '6546f9a2138cd7d606a9e2a8be931fead3ed147c'}, 'skills/implementaudit/scripts/canonical_custody.py': {'bytes': 43865, 'sha256': '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 'mode': 493, 'git_blob': '74b5159a87a730cbb6cdbe25d3338f8a943f2f74'}, 'skills/implementaudit/scripts/canonical_hot_projection.py': {'bytes': 144711, 'sha256': '5e9835369f9f5ea45557654771c85bdd220616cae0ee0caf1f2db84f775e5a16', 'mode': 493, 'git_blob': 'd3be5db191cdd18f0253a73d9370fa15c5096d70'}, 'skills/implementaudit/scripts/canonical_rotation_inputs.py': {'bytes': 66829, 'sha256': '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 'mode': 420, 'git_blob': '3c7ab3082bc8016e245f6f5028aa599dede9e5c7'}, 'skills/implementaudit/scripts/claim-run-rotation.py': {'bytes': 405334, 'sha256': '913bbc2bfadac6aa566d8c1b055d7a57a720cd9584a3bf47bee77995598c35a8', 'mode': 420, 'git_blob': 'b725356c82e23cb1a3bffc986531c98d4381a578'}, 'skills/implementaudit/scripts/claim-run.sh': {'bytes': 31252, 'sha256': '3ad89898aeb6b0254f685429d81a1403781cc5593808158e3a0b26ce228c50e3', 'mode': 420, 'git_blob': 'f80adc40153f90334f57f5fd3c4097fb4700527e'}, 'skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262655, 'sha256': '5ed3c08caf345bdc71d78bb6cdd9d538b8632ce877d993f659d17070aa4498ca', 'mode': 493, 'git_blob': 'f8ff7c8ffe8770eacd19584ba57b36f35938f75f'}, 'skills/implementaudit/scripts/read-canonical-pair.py': {'bytes': 33954, 'sha256': '4cd0a53d4a86789514046f12a528f9b6159bfe9afde8a3ff2f5c76eafca8143b', 'mode': 493, 'git_blob': '79a91f97f966f113f58d0292560fcf601c2c7b23'}, 'skills/implementaudit/scripts/rotate-canonical-state.py': {'bytes': 191703, 'sha256': '2c83147afe58c274df9081534c2e9df92a48487013f73eabdd6663e420a95aa0', 'mode': 493, 'git_blob': '2295983a8e213a92de55f2c8c82eaa0585aa037e'}, 'skills/implementaudit/scripts/validate-run-root.sh': {'bytes': 128888, 'sha256': 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 'mode': 420, 'git_blob': 'be91a7a7adcda3a4a96709f691f36cf3c55a9ea5'}, 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262655, 'sha256': '4a233223cbc0fdddd590205eb77208e8d791a998fb3e09cc4b62acc01bd3fa16', 'mode': 420, 'git_blob': 'b3c666f58f6c6e9b6b30f205af57a644b09ea51e'}, 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py': {'bytes': 411745, 'sha256': 'ad3c2fec625e112ea3d2a0dada66be8a9800e650976bd3aca2509fd14246cb02', 'mode': 493, 'git_blob': 'a4c94f45b12d0dd5b3ab2f1e40dea3a4306bc074'}, 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py': {'bytes': 5191, 'sha256': 'ea69123930803e428630b51565b6c7f58d079262f3feda34d95c31f0fdd6375f', 'mode': 493, 'git_blob': 'cc7cf0eca3ea04702178327a564ec06e12b61d10'}, 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262082, 'sha256': 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b', 'mode': 420, 'git_blob': 'cb19382cfd524f134fc0d5059609c6cbf740b3d6'}, 'test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262017, 'sha256': '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8', 'mode': 420, 'git_blob': 'e647d011133d6d2419f45aeeafb2fea7dbd9aef8'}, 'test-support/r5-dg18-managed-named-source-history/77dd1286/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262495, 'sha256': 'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05', 'mode': 493, 'git_blob': 'ea902215904241b7eaef9f12625b75fd2d17a083'}, 'test-support/r5-dg18-native-compatibility-source-history/97c075fa/skills/implementaudit/scripts/compile-work-graph.py': {'bytes': 262316, 'sha256': '3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9', 'mode': 493, 'git_blob': '32f9d7361c455ec22965430f77aa92b04e49e0e9'}, 'test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py': {'bytes': 109268, 'sha256': '7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182', 'mode': 420, 'git_blob': '928f8967e27ead7680903b5540dc158bfd2f6bf8'}, 'tests/reproducible-release-asset.test.sh': {'bytes': 13070, 'sha256': '550a92a48989a2a9987b3d51c26a3198cf4828aad28fd3ffe8815fea6399019d', 'mode': 493, 'git_blob': 'be3cdc20dbfaa28327af209d23f267d92708ae86'}}
GROUPS = {'composite': ['scripts/operational-evidence.py', 'scripts/operational_query_policy.py', 'scripts/work-graph-continuity-transport.py', 'skills/implementaudit/scripts/canonical_custody.py', 'skills/implementaudit/scripts/canonical_hot_projection.py', 'skills/implementaudit/scripts/canonical_rotation_inputs.py', 'skills/implementaudit/scripts/claim-run-rotation.py', 'skills/implementaudit/scripts/claim-run.sh', 'skills/implementaudit/scripts/compile-work-graph.py', 'skills/implementaudit/scripts/read-canonical-pair.py', 'skills/implementaudit/scripts/rotate-canonical-state.py', 'skills/implementaudit/scripts/validate-run-root.sh', 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py', 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py', 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py'], 'c5': ['fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-native-compatibility-python312.json', 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json', 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-native-compatibility-execution-profile.json', 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json', 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json', 'scripts/build-release-asset.sh', 'scripts/check-package-contract.sh', 'scripts/load-work-graph-c5-executor.py', 'scripts/package-contract.py', 'scripts/qualify-work-graph-c5-setup.py', 'scripts/qualify-work-graph-finite-leaf.py', 'scripts/qualify-work-graph-prefix.py', 'scripts/qualify-work-graph-verifier.py', 'scripts/repro-event-capture.py', 'scripts/verify-package.sh', 'scripts/work-graph-c5-executor.py', 'scripts/work-graph-c5-inputs.py', 'scripts/work-graph-c5-live-gate.py', 'scripts/work-graph-c5-provider-inputs.py', 'scripts/work-graph-completion.py', 'scripts/write-release-checksums.sh', 'skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-dg18-managed-named-source-history/77dd1286/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-dg18-native-compatibility-source-history/97c075fa/skills/implementaudit/scripts/compile-work-graph.py', 'test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py', 'tests/reproducible-release-asset.test.sh'], 'join': ['scripts/native-join-completion.py', 'skills/implementaudit/scripts/compile-work-graph.py', 'source-peers/route-graph/skills/implementaudit/scripts/compile-work-graph.py']}
FILE_LIMIT = 1024 * 1024
TOTAL_LIMIT = 8 * FILE_LIMIT
MEMBER_LIMIT = 64


@lru_cache(maxsize=1)
def prime(root):
    root = Path(root).resolve(strict=True)
    if not 0 < len(MEMBERS) <= MEMBER_LIMIT:
        raise ValueError('retained real-host-0175 fixture member bound differs')
    command = ['git', '--no-replace-objects', '-C', str(root)]
    environment = {**os.environ, 'GIT_ALLOW_PROTOCOL': '', 'GIT_NO_LAZY_FETCH': '1',
                   'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                   'GIT_OPTIONAL_LOCKS': '0'}
    def git(*args, data=None):
        return subprocess.run(command + list(args), input=data, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=True).stdout
    if git('rev-parse', COMMIT + '^{tree}').strip().decode() != TREE:
        raise ValueError('retained real-host-0175 fixture commit/tree differs')
    observed = {}
    for row in git('ls-tree', '-rz', COMMIT, '--', *sorted(MEMBERS)).split(b'\0'):
        if row:
            header, name = row.split(b'\t', 1)
            mode, kind, oid = header.split()
            if kind != b'blob' or mode not in (b'100644', b'100755'):
                raise ValueError('retained real-host-0175 fixture is not an ordinary Git blob')
            observed[name.decode()] = (int(mode[-3:], 8), oid.decode())
    if observed != {name: (row['mode'], row['git_blob']) for name, row in MEMBERS.items()}:
        raise ValueError('retained real-host-0175 fixture exact path population differs')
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
            raise ValueError('retained real-host-0175 fixture source differs: ' + name)
        total += count
        if total > TOTAL_LIMIT:
            raise ValueError('retained real-host-0175 fixture exceeds its fixed test bound')
        files[name] = body, row['mode']
        offset = end + 1 + count + 1
    if offset != len(raw):
        raise ValueError('retained real-host-0175 fixture has trailing object data')
    return files


def materialize(root, destination, group):
    if group not in GROUPS:
        raise ValueError('unknown retained real-host-0175 fixture group')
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
            raise ValueError('retained real-host-0175 fixture readback differs')
    return destination
