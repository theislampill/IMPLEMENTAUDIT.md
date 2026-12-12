"""Exact private-parent fixture inputs for a public, complete-history checkout."""
from pathlib import Path
import hashlib
import subprocess

# Original commit:path, physical blob, byte count and content digest.
MEMBERS = {
    '262475a05bd0ce422cfb37e84edb3e4cc26f774a:scripts/build-release-asset.sh': ('23f55b275cd105db845f8ec3640210a5c1702607', 29348, 'af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909'),
    '262475a05bd0ce422cfb37e84edb3e4cc26f774a:scripts/package-contract.py': ('8c8128654aeb765e784dbc99295469de4973f3bc', 55181, 'fffde5ba9124f71d96b76e90f92201e29a3c47730fd56a483207989cbf06b0dc'),
    '262475a05bd0ce422cfb37e84edb3e4cc26f774a:skills/implementaudit/scripts/compile-work-graph.py': ('29a78b06831bbb88602c0d6bb219fa89639fc626', 261897, '0b60c0a66266c962d81fd0d242917fbe64e1413ef0ab4fe35860a384566e1895'),
    '262475a05bd0ce422cfb37e84edb3e4cc26f774a:scripts/load-work-graph-c5-executor.py': ('4780572c496b0e58149c07fca19c50a2ef0b1da8', 108418, 'b355f9c5b36183052a0619166f82ddd6da801c4892e5e137d8ba86f84a692619'),
    '262475a05bd0ce422cfb37e84edb3e4cc26f774a:scripts/qualify-work-graph-c5-setup.py': ('1c25ccfc3b7f4654761959b51ca38fe06443f9b6', 94849, '090d5f4e12d04bcef3cf3eca7d8fee9c0db6ca148ca656229502d03ae12e8bf9'),
    'bd92073f4e1cf79edddea2f3079c27eb8b892d91:scripts/build-release-asset.sh': ('23f55b275cd105db845f8ec3640210a5c1702607', 29348, 'af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909'),
    'bd92073f4e1cf79edddea2f3079c27eb8b892d91:scripts/package-contract.py': ('8c8128654aeb765e784dbc99295469de4973f3bc', 55181, 'fffde5ba9124f71d96b76e90f92201e29a3c47730fd56a483207989cbf06b0dc'),
    'bd92073f4e1cf79edddea2f3079c27eb8b892d91:skills/implementaudit/scripts/compile-work-graph.py': ('d5a87c664ca287b856b5e4383397815186f87ba8', 261836, 'f30a5551d4edef57fcd642fbc0c784b17dcf76bdba447d870008e7090bf240c4'),
    'bd92073f4e1cf79edddea2f3079c27eb8b892d91:scripts/load-work-graph-c5-executor.py': ('fc8bf5ed41017b0e6b543d12fc90d91479f9e1c0', 111245, '48c1b5165766b252248d5ceb80b4f258eb0e47c336b1da02b5ec3575fec30767'),
    'bd92073f4e1cf79edddea2f3079c27eb8b892d91:scripts/qualify-work-graph-c5-setup.py': ('cf5ca36969cae3c4e6245402a5efff95270f2707', 96015, '51cbf0389ab1acaad3d91c68ddf3d87b6dc7101c52f12ee885b2844df8933b2d'),
    '5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985:scripts/build-release-asset.sh': ('23f55b275cd105db845f8ec3640210a5c1702607', 29348, 'af427508b62e5de8235b98d04f14ecb24bf4e7b38b9104a90ff79d0f890a5909'),
    '5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985:scripts/package-contract.py': ('8c8128654aeb765e784dbc99295469de4973f3bc', 55181, 'fffde5ba9124f71d96b76e90f92201e29a3c47730fd56a483207989cbf06b0dc'),
    '5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985:skills/implementaudit/scripts/compile-work-graph.py': ('5e54162e8a4a6629815528d6a64b4e0724490030', 262037, '0c236b6238df7c98edf3ec6a3f16522dbf3c63e8a041677a999949cb8cd44567'),
    '5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985:scripts/load-work-graph-c5-executor.py': ('24dc00c5cfd8bc26bb72c6b560504241fc040c1c', 109486, '4aa9c44c49d758eb4d7542ed1d2bda76b826066eaefe790578d1894144a185b0'),
    '5e4f639a3b4e15fa457f4b7ec91295e1dc1a2985:scripts/qualify-work-graph-c5-setup.py': ('ba55125c278edfb9f2c2b0137b953d1b69bbb669', 95234, 'd913d1d8cd15decbec8fb06ee3098ef834d269e16f230897bd070632c95a4c6c'),
}


def retained_parent(root, commit, name):
    oid, size, digest = MEMBERS[commit + ':' + name]
    raw = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                   'cat-file', 'blob', oid])
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('changed retained merge-parent specimen')
    return raw
