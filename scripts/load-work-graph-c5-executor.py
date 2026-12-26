#!/usr/bin/env python3
"""Separate fixed genuine-C5 executor source owner; no default whitelist change.

The outer caller must bind the exact loader buffer it executes. A read of this
file is physical currentness only. Post-commit comparison metadata has no live
custody or completion authority and cannot select commands or source members.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import types

ROOT=Path(__file__).absolute().parents[1]
LOADER='scripts/load-work-graph-c5-executor.py'
MAX_SOURCE_BYTES=1024**2
PREFIX = 'scripts/qualify-work-graph-prefix.py'
BASE = 'scripts/work-graph-c5-inputs.py'
PROVIDER = 'scripts/work-graph-c5-provider-inputs.py'
EVENT = 'scripts/repro-event-capture.py'
COMPLETION = 'scripts/work-graph-completion.py'
COMPILER = 'skills/implementaudit/scripts/compile-work-graph.py'
QUALIFIER = 'scripts/qualify-work-graph-verifier.py'
GATE = 'scripts/work-graph-c5-live-gate.py'
EXECUTOR = 'scripts/work-graph-c5-executor.py'
BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-system-python312.json'
PROVIDER_SELECTION = 'fixtures/work-graph-c5-inputs/package-venv-python312.json'
EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-execution-profile.json'
PROFILE='FIXED_GENUINE_C5_PRODUCER_EFFECT_ORIGINAL48_V1'
PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': '86f4e02dbf7b25ee3a4dab2fb90ef4dd3e21cfe350e8ce38470e36c4f4733016', 'scripts/work-graph-c5-inputs.py': 'c9dc12fb3d9c12c8161426956944730ba543f66ffec0c36abd8a1193f3c5cd4f', 'scripts/work-graph-c5-provider-inputs.py': '9b29c100a2b89fe6f53072f726f990ecd115cdb6f7bff574e2e62b48099baff4', 'scripts/repro-event-capture.py': 'f8238acbb6aea7bb1c246774ee780149abad56c9221fe31640d522e53f8da443', 'scripts/work-graph-completion.py': '1a73009c7085c66797d9310258b2b1d723f304a0034cbc6a7ce16e1c97283b92', 'skills/implementaudit/scripts/compile-work-graph.py': '1824b1f9d38c53d45016ed249926784c958cfd24b59920df2252ef366f6ec46b', 'scripts/qualify-work-graph-verifier.py': 'b06561d44f48d49aef97f9a29364e4016cdff44782381d1cca258a86420171a0', 'scripts/work-graph-c5-live-gate.py': '5221b3039263ba42ededa080591cd9e23608e44ee601ad8b72b7eba590a7be60', 'scripts/work-graph-c5-executor.py': '3be657bce635eafccf0b000dedb85e2ae62cb95c874b03c953c192738b9524ce', 'fixtures/work-graph-c5-inputs/execution-system-python312.json': 'c22e25897db88cb86a345a79ff5da39ef7b335571aff8786617ea6c82a4ac1fa', 'fixtures/work-graph-c5-inputs/package-venv-python312.json': 'c6ba97cd3be936284eab790b3b35cec92c4f84252086c817eabbd372c2c68014', 'fixtures/work-graph-c5-inputs/genuine-execution-profile.json': '5dbcaddb4d33ee046592030c49108e859fd104c75e138d3be614b4cc82c194b1'})
ORIGINS=types.MappingProxyType({'base_logical_key': 'fixtures/work-graph-c5-inputs/system-python312.json', 'base_actual_member': 'fixtures/work-graph-c5-inputs/execution-system-python312.json', 'provider_actual_member': 'fixtures/work-graph-c5-inputs/package-venv-python312.json'})
CURRENT_PROFILE='FIXED_GENUINE_C5_PRODUCER_EFFECT_CURRENT_COMPOSITE_20261027_V1'
CURRENT_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-current-composite-python312.json'
CURRENT_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-current-venv-python312.json'
CURRENT_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-current-execution-profile.json'
CURRENT_PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': '49a559777539285a7a31886686459134a1e135675f2e542c079a0b71360b5bd1', 'scripts/work-graph-c5-provider-inputs.py': '05bcb64db1ad0787ce8704846ea0ee4f3127f24d2dc471a9abcb14736937b81a', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '25f2c24645cc65ed4b9bfbd70bb2d0ce26eb6accc51de0af0df06b3bdff5b627', 'scripts/qualify-work-graph-verifier.py': 'c090833db1049c5922d78875fab4630ed686e23e56f5aca1926db482457c6c13', 'scripts/work-graph-c5-live-gate.py': '4979cc5aa810cf2abdbca67cd70c553b624d6f8d643d2c1ea2e643845fab6c25', 'scripts/work-graph-c5-executor.py': '3c8d532cc72b379b2e9cc19e00968ac7949204208489df7445f7bda98cead232', 'fixtures/work-graph-c5-inputs/execution-current-composite-python312.json': '88f4ca9e83145e25b335e6c6ebc413e57e27a80a4659276ba8b7a6cd58e1ca74', 'fixtures/work-graph-c5-inputs/package-current-venv-python312.json': '7a2bf024717d56bf5316fe70227d14202509bde0bbd39a20214b39f97986d923', 'fixtures/work-graph-c5-inputs/genuine-current-execution-profile.json': '40803e190ad9f4c017407d17b6a5560bfb5de1518d766277c97349b88907d033'})
CURRENT_ORIGINS=types.MappingProxyType(dict(base_logical_key=ORIGINS['base_logical_key'],
    base_actual_member=CURRENT_BASE_SELECTION, provider_actual_member=CURRENT_PROVIDER_SELECTION))


# Explicit new closed tuple; previous support/runtime bytes retained in test-support.
TASK_PROFILE='FIXED_GENUINE_C5_PRODUCER_EFFECT_SOL_TASK_LINUX_20261029_V1'
TASK_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-sol-task-python312.json'
TASK_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-sol-task-venv-python312.json'
TASK_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-sol-task-execution-profile.json'
TASK_PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': '49a559777539285a7a31886686459134a1e135675f2e542c079a0b71360b5bd1', 'scripts/work-graph-c5-provider-inputs.py': '05bcb64db1ad0787ce8704846ea0ee4f3127f24d2dc471a9abcb14736937b81a', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '25f2c24645cc65ed4b9bfbd70bb2d0ce26eb6accc51de0af0df06b3bdff5b627', 'scripts/qualify-work-graph-verifier.py': 'c090833db1049c5922d78875fab4630ed686e23e56f5aca1926db482457c6c13', 'scripts/work-graph-c5-live-gate.py': '4979cc5aa810cf2abdbca67cd70c553b624d6f8d643d2c1ea2e643845fab6c25', 'scripts/work-graph-c5-executor.py': '3c8d532cc72b379b2e9cc19e00968ac7949204208489df7445f7bda98cead232', 'fixtures/work-graph-c5-inputs/execution-sol-task-python312.json': 'e244d797a8808feee51b981c4182ffcfe567f5affb467428e9f93a37e72b745e', 'fixtures/work-graph-c5-inputs/package-sol-task-venv-python312.json': 'cf53875d2414184a48b153a139ebc7298483b33876c7379aa07d8450536ca446', 'fixtures/work-graph-c5-inputs/genuine-sol-task-execution-profile.json': 'ad043e04ca9a08add791a0a3378df33de7ed27c6ee923ced84d733321a5da760'})
TASK_ORIGINS=types.MappingProxyType(dict(base_logical_key=ORIGINS["base_logical_key"], base_actual_member=TASK_BASE_SELECTION, provider_actual_member=TASK_PROVIDER_SELECTION))

# Separate prospective two-original shared-image profile; historical tuples above remain immutable.
CORRESPONDENCE_PROFILE='FIXED_GENUINE_C5_SHARED_IMAGE_CORRESPONDENCE_20261031_V1'
CORRESPONDENCE_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-correspondence-python312.json'
CORRESPONDENCE_ORIGINS=types.MappingProxyType(dict(TASK_ORIGINS,base_actual_member=CORRESPONDENCE_BASE_SELECTION))
CORRESPONDENCE_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-correspondence-execution-profile.json'
CORRESPONDENCE_PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': '49a559777539285a7a31886686459134a1e135675f2e542c079a0b71360b5bd1', 'scripts/work-graph-c5-provider-inputs.py': '05bcb64db1ad0787ce8704846ea0ee4f3127f24d2dc471a9abcb14736937b81a', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '25f2c24645cc65ed4b9bfbd70bb2d0ce26eb6accc51de0af0df06b3bdff5b627', 'scripts/qualify-work-graph-verifier.py': 'c090833db1049c5922d78875fab4630ed686e23e56f5aca1926db482457c6c13', 'scripts/work-graph-c5-live-gate.py': '4979cc5aa810cf2abdbca67cd70c553b624d6f8d643d2c1ea2e643845fab6c25', 'scripts/work-graph-c5-executor.py': '3c8d532cc72b379b2e9cc19e00968ac7949204208489df7445f7bda98cead232', 'fixtures/work-graph-c5-inputs/execution-correspondence-python312.json': '70b152d79a3921f9c5772121e7f1ab1ce63266445b308e632c706c7e87c40163', 'fixtures/work-graph-c5-inputs/package-sol-task-venv-python312.json': 'cf53875d2414184a48b153a139ebc7298483b33876c7379aa07d8450536ca446', 'fixtures/work-graph-c5-inputs/genuine-correspondence-execution-profile.json': '9463226d36ea19e51e9b0a6b9a753968600ca55cf4e6a7b41024941d1108f8a3'})

# Public-base derivative of the independently qualified streaming executor.
# The public compiler/qualifier and every preceding tuple stay unchanged.
PUBLIC_STREAMING_SOURCE_REVISION='DG16_PUBLIC_BASE_STREAMING_OWNED_DIGEST_SOURCE_20261101_V1'
PUBLIC_STREAMING_EXECUTOR_SHA256='5b9d9fea7f67dd3ab3a58ee4ff648ee07c0f3ce9cbf069629f33906c04c6cfcf'
PUBLIC_STREAMING_PINS=types.MappingProxyType({
    profile:types.MappingProxyType(dict(pins,**{EXECUTOR:PUBLIC_STREAMING_EXECUTOR_SHA256}))
    for profile,pins in ((CURRENT_PROFILE,CURRENT_PINS),(CORRESPONDENCE_PROFILE,CORRESPONDENCE_PINS))})


# Exact composed source successor; runtime, executor and old revision stay fixed.
CURRENT105_SOURCE_REVISION='DG16_CURRENT105_CLOSED_RUNTIME_SOURCE_20261104_V1'
CURRENT105_QUALIFIER_SHA256='0f148dc343a955dde59c7b6a22d89d5885c920cd4c6ceeba455cec80b88adc23'
CURRENT105_PINS=types.MappingProxyType({
    profile:types.MappingProxyType(dict(pins,**{QUALIFIER:CURRENT105_QUALIFIER_SHA256}))
    for profile,pins in PUBLIC_STREAMING_PINS.items()})


# Exact successor for the composed continuity repair. The R2 V1 tuple and
# every runtime selection remain unchanged; this revision adds no authority.
CURRENT105_COMPOSED_SOURCE_REVISION='DG16_CURRENT105_COMPOSED_CONTINUITY_SOURCE_20261104_V2'
CURRENT105_COMPOSED_COMPILER_SHA256='bce6f3bad3a98f850cb5d30e1df21ca8da237ba20609d49a609cccef1a81f21e'
CURRENT105_COMPOSED_PINS=types.MappingProxyType({
    profile:types.MappingProxyType(dict(pins,**{COMPILER:CURRENT105_COMPOSED_COMPILER_SHA256}))
    for profile,pins in CURRENT105_PINS.items()})


# Explicit fresh subject/current-host successor; all preceding pins remain unchanged.
R4_CORRESPONDENCE_PROFILE='FIXED_GENUINE_C5_SHARED_IMAGE_CORRESPONDENCE_R4_CURRENT_HOST_20261104_V1'
R4_SOURCE_REVISION='DG16_R4_OWNED_CURRENT_HOST_SOURCE_20261104_V1'
R4_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r4-current-host-python312.json'
R4_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-r4-owned-venv-python312.json'
R4_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r4-correspondence-execution-profile.json'
R4_ORIGINS=types.MappingProxyType(dict(base_logical_key=ORIGINS['base_logical_key'],base_actual_member=R4_BASE_SELECTION,provider_actual_member=R4_PROVIDER_SELECTION))
R4_PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': '99c833db89500f2784f4f625cb757a56acc71eb688094bc9fc51f1c9440c694a', 'scripts/work-graph-c5-provider-inputs.py': '34699698d49f10c854b6f831bf38b856adb84791bf848e26fc105a1f1687a776', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': 'bce6f3bad3a98f850cb5d30e1df21ca8da237ba20609d49a609cccef1a81f21e', 'scripts/qualify-work-graph-verifier.py': '0f148dc343a955dde59c7b6a22d89d5885c920cd4c6ceeba455cec80b88adc23', 'scripts/work-graph-c5-live-gate.py': '4979cc5aa810cf2abdbca67cd70c553b624d6f8d643d2c1ea2e643845fab6c25', 'scripts/work-graph-c5-executor.py': '019bfc7b069295759847a1668345cae7112a789a9392a6233f4b7119c1cc237d', 'fixtures/work-graph-c5-inputs/execution-r4-current-host-python312.json': '83dadabffcc276d29748c210d9ca6c5c776fecb655d173ae577d8b7fedc16cf2', 'fixtures/work-graph-c5-inputs/package-r4-owned-venv-python312.json': 'c7d405ab460ecabf85ccb4ce13f6df97d0564a7aaa2cd0b6073478272e06bf17', 'fixtures/work-graph-c5-inputs/genuine-r4-correspondence-execution-profile.json': 'd7c89be13320e4c9ee98702b64a07232d8646d190be48adfc5e08724b4ade9f6'})


R4_MEMO_SOURCE_REVISION='DG16_R4_GUARDED_PREFIX_READBACK_SOURCE_20261104_V2'
R4_MEMO_PINS=types.MappingProxyType(dict(R4_PINS, **{GATE:'a5ec1232870739da0f7f987fef804b9098c719db92f12abf09e850d08f90c7d9'}))
R4_ORIGINAL_GATE_MEMBER='fixtures/work-graph-c5-inputs/r4-live-gate-original-v1.py.txt'


R4_COPY_MEMO_SOURCE_REVISION='DG16_R4_GUARDED_SOURCE_COPY_ADMISSION_20261104_V3'
R4_COPY_MEMO_PINS=types.MappingProxyType(dict(R4_MEMO_PINS, **{GATE:'4ed3413327b0fa6337d49245d144f1db3a52fe0d133671665041dffb04db602e'}))
R4_PREFIX_GATE_MEMBER='fixtures/work-graph-c5-inputs/r4-live-gate-prefix-v2.py.txt'


# Composed successor for received DG16 and DG18 owners. No old pin is rewritten.
R4_COMPOSED_SOURCE_REVISION='DG16_DG18_R4_COMPOSED_SOURCE_20261104_V4'
R4_COMPOSED_OWNER_PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': '99c833db89500f2784f4f625cb757a56acc71eb688094bc9fc51f1c9440c694a', 'scripts/work-graph-c5-provider-inputs.py': '34699698d49f10c854b6f831bf38b856adb84791bf848e26fc105a1f1687a776', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': 'addcae949fdab009f7f0b4a9f023392309841c1798357ca89f9ec2b84d4c8ba9', 'scripts/qualify-work-graph-verifier.py': '8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b', 'scripts/work-graph-c5-live-gate.py': '4ed3413327b0fa6337d49245d144f1db3a52fe0d133671665041dffb04db602e', 'scripts/work-graph-c5-executor.py': '019bfc7b069295759847a1668345cae7112a789a9392a6233f4b7119c1cc237d'})
R4_COMPOSED_PINS=types.MappingProxyType({
    CURRENT_PROFILE:types.MappingProxyType(dict(CURRENT105_COMPOSED_PINS[CURRENT_PROFILE],**R4_COMPOSED_OWNER_PINS)),
    CORRESPONDENCE_PROFILE:types.MappingProxyType(dict(CURRENT105_COMPOSED_PINS[CORRESPONDENCE_PROFILE],**R4_COMPOSED_OWNER_PINS)),
    R4_CORRESPONDENCE_PROFILE:types.MappingProxyType(dict(R4_PINS,**R4_COMPOSED_OWNER_PINS)),
})

R4_PREFIX_RESULT_SOURCE_REVISION='DG16_R4_GUARDED_PREFIX_RESULT_ADMISSION_20261104_V5'
R4_COPY_GATE_MEMBER='fixtures/work-graph-c5-inputs/r4-source-copy-gate-v3.py'
R4_PREFIX_RESULT_PINS=types.MappingProxyType(dict(R4_COMPOSED_PINS[R4_CORRESPONDENCE_PROFILE],
    **{GATE: 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5'}))


# Explicit build-local package compression successor; historical tuples are immutable.
R4_BUILD_CACHE_PROFILE='FIXED_GENUINE_C5_SHARED_IMAGE_CORRESPONDENCE_R4_BUILD_LOCAL_COMPRESSION_20261104_V1'
R4_BUILD_CACHE_SOURCE_REVISION='DG16_R4_BUILD_LOCAL_COMPRESSION_SOURCE_20261104_V6'
R4_BUILD_CACHE_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r4-build-local-compression-python312.json'
R4_BUILD_CACHE_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r4-build-local-compression-execution-profile.json'
R4_BUILD_CACHE_ORIGINS=types.MappingProxyType(dict(R4_ORIGINS,base_actual_member=R4_BUILD_CACHE_BASE_SELECTION))
R4_BUILD_CACHE_PINS=types.MappingProxyType(dict(
    {name:pin for name,pin in R4_PREFIX_RESULT_PINS.items() if name not in (R4_BASE_SELECTION,R4_EXECUTION_SELECTION)},
    **{'scripts/work-graph-c5-inputs.py': 'dbe0eb5765a249b02f13f97c379a83da7b7a6c68ba2c8320100cd973381c2b6e', 'scripts/work-graph-c5-executor.py': 'ac9a7ea7f364c235aa1192a715a4c33c712bcd249275eb8bdce7064702a4bf4d', 'fixtures/work-graph-c5-inputs/execution-r4-build-local-compression-python312.json': '25c8348ef3f03bb9bb60c234ac6701cc35cf498902fcec4164868f9c48f1f70f', 'fixtures/work-graph-c5-inputs/genuine-r4-build-local-compression-execution-profile.json': '83cfa2de999dc79aaca5aa7973bfa56ec334a4698c42a4c5f4b0706c4c80c60a'}))
R4_BUILD_CACHE_PHYSICAL_HISTORY=types.MappingProxyType({'scripts/work-graph-c5-inputs.py': ('fixtures/work-graph-c5-inputs/r4-inputs-before-build-cache-v5.py', '99c833db89500f2784f4f625cb757a56acc71eb688094bc9fc51f1c9440c694a'), 'scripts/work-graph-c5-executor.py': ('fixtures/work-graph-c5-inputs/r4-executor-before-build-cache-v5.py', '019bfc7b069295759847a1668345cae7112a789a9392a6233f4b7119c1cc237d')})

# Reviewed initialization successor; same bounded C5 execution policy and provider.
R4_INITIALIZATION_SOURCE_REVISION = 'DG16_DG17_DG18_R4_CONTROLLER_INITIALIZATION_SOURCE_20261104_V1'
R4_INITIALIZATION_PINS = types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': 'dbe0eb5765a249b02f13f97c379a83da7b7a6c68ba2c8320100cd973381c2b6e', 'scripts/work-graph-c5-provider-inputs.py': '34699698d49f10c854b6f831bf38b856adb84791bf848e26fc105a1f1687a776', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '1e33ab31553903ca64f58b64673371e0ec4efdf3208031db79f50898744ca033', 'scripts/qualify-work-graph-verifier.py': '8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b', 'scripts/work-graph-c5-live-gate.py': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'scripts/work-graph-c5-executor.py': 'ac9a7ea7f364c235aa1192a715a4c33c712bcd249275eb8bdce7064702a4bf4d', 'fixtures/work-graph-c5-inputs/package-r4-owned-venv-python312.json': 'c7d405ab460ecabf85ccb4ce13f6df97d0564a7aaa2cd0b6073478272e06bf17', 'fixtures/work-graph-c5-inputs/execution-r4-build-local-compression-python312.json': '25c8348ef3f03bb9bb60c234ac6701cc35cf498902fcec4164868f9c48f1f70f', 'fixtures/work-graph-c5-inputs/genuine-r4-build-local-compression-execution-profile.json': '83cfa2de999dc79aaca5aa7973bfa56ec334a4698c42a4c5f4b0706c4c80c60a'})
R4_INITIALIZATION_PHYSICAL_HISTORY = types.MappingProxyType({'skills/implementaudit/scripts/compile-work-graph.py': ('test-support/r4-controller-initialization-history/f0b9-source/skills/implementaudit/scripts/compile-work-graph.py', 'addcae949fdab009f7f0b4a9f023392309841c1798357ca89f9ec2b84d4c8ba9')})

# Windows spelling repair successor; same bounded C5 execution policy and provider.
R5_WINDOWS_INITIALIZATION_SOURCE_REVISION = 'DG16_DG17_DG18_R5_WINDOWS_INITIALIZATION_SOURCE_20261105_V1'
R5_WINDOWS_INITIALIZATION_PINS = types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': 'dbe0eb5765a249b02f13f97c379a83da7b7a6c68ba2c8320100cd973381c2b6e', 'scripts/work-graph-c5-provider-inputs.py': '34699698d49f10c854b6f831bf38b856adb84791bf848e26fc105a1f1687a776', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '62c3b0fb95bbf006ef81e981a16325395e6165ae65c901f667de0e60bf74de3c', 'scripts/qualify-work-graph-verifier.py': '8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b', 'scripts/work-graph-c5-live-gate.py': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'scripts/work-graph-c5-executor.py': 'ac9a7ea7f364c235aa1192a715a4c33c712bcd249275eb8bdce7064702a4bf4d', 'fixtures/work-graph-c5-inputs/package-r4-owned-venv-python312.json': 'c7d405ab460ecabf85ccb4ce13f6df97d0564a7aaa2cd0b6073478272e06bf17', 'fixtures/work-graph-c5-inputs/execution-r4-build-local-compression-python312.json': '25c8348ef3f03bb9bb60c234ac6701cc35cf498902fcec4164868f9c48f1f70f', 'fixtures/work-graph-c5-inputs/genuine-r4-build-local-compression-execution-profile.json': '83cfa2de999dc79aaca5aa7973bfa56ec334a4698c42a4c5f4b0706c4c80c60a'})
R5_WINDOWS_INITIALIZATION_PHYSICAL_HISTORY = types.MappingProxyType({'skills/implementaudit/scripts/compile-work-graph.py': ('test-support/r5-windows-initialization-history/75e2da4-source/skills/implementaudit/scripts/compile-work-graph.py', '1e33ab31553903ca64f58b64673371e0ec4efdf3208031db79f50898744ca033')})

# Windows bounded-capture repair successor; same bounded C5 execution policy and provider.
R5_WINDOWS_CAPTURE_SOURCE_REVISION = 'DG16_DG17_DG18_R5_WINDOWS_CAPTURE_SOURCE_20261105_V1'
R5_WINDOWS_CAPTURE_PINS = types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': 'dbe0eb5765a249b02f13f97c379a83da7b7a6c68ba2c8320100cd973381c2b6e', 'scripts/work-graph-c5-provider-inputs.py': '34699698d49f10c854b6f831bf38b856adb84791bf848e26fc105a1f1687a776', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '2e447dd27364918d7c0f5b508f17650fd2cc9a5c716ffe105c35ecbcb66a533e', 'scripts/qualify-work-graph-verifier.py': '8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b', 'scripts/work-graph-c5-live-gate.py': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'scripts/work-graph-c5-executor.py': 'ac9a7ea7f364c235aa1192a715a4c33c712bcd249275eb8bdce7064702a4bf4d', 'fixtures/work-graph-c5-inputs/package-r4-owned-venv-python312.json': 'c7d405ab460ecabf85ccb4ce13f6df97d0564a7aaa2cd0b6073478272e06bf17', 'fixtures/work-graph-c5-inputs/execution-r4-build-local-compression-python312.json': '25c8348ef3f03bb9bb60c234ac6701cc35cf498902fcec4164868f9c48f1f70f', 'fixtures/work-graph-c5-inputs/genuine-r4-build-local-compression-execution-profile.json': '83cfa2de999dc79aaca5aa7973bfa56ec334a4698c42a4c5f4b0706c4c80c60a'})
R5_WINDOWS_CAPTURE_PHYSICAL_HISTORY = types.MappingProxyType({'skills/implementaudit/scripts/compile-work-graph.py': ('test-support/r5-windows-capture-history/d2747b7-source/skills/implementaudit/scripts/compile-work-graph.py', '62c3b0fb95bbf006ef81e981a16325395e6165ae65c901f667de0e60bf74de3c')})

R5_HOSTED_PROFILE='FIXED_GENUINE_C5_SHARED_IMAGE_R5_HOSTED_UBUNTU24_SINGLE_COPY_20261105_V1'
R5_HOSTED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_SINGLE_COPY_SOURCE_20261105_V1'
R5_HOSTED_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-python312.json'
R5_HOSTED_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-python312.json'
R5_HOSTED_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-execution-profile.json'
R5_HOSTED_PINS=types.MappingProxyType({'scripts/qualify-work-graph-prefix.py': 'ff5dbdce5b4419268b0fc11c4659763ad68d40e32f18f721b6093a7dd269b7ab', 'scripts/work-graph-c5-inputs.py': '2befafe8c933467bd6dffbe2d4d27b09b4d6e3b52cab3e1ce680ac061a49310a', 'scripts/work-graph-c5-provider-inputs.py': 'e6cb523c3ce2f59fcdb2a1ed90db75d987ca59456dc423d82aceeeaff01d594f', 'scripts/repro-event-capture.py': 'e1e40d28121f648ab1742ecc169d70e4a1f54054419225a12a696d3ac14f0d08', 'scripts/work-graph-completion.py': '70137df6459caa3eecbf847580a34968d13aa1991eae6208e37ea84e60f556eb', 'skills/implementaudit/scripts/compile-work-graph.py': '3649a8dc856e29ce11b6daa5861351cc1c21bf9c7a9b4f5a2ddde12108d8581f', 'scripts/qualify-work-graph-verifier.py': '8cc8342f025866ffaf8c98cc1dd33d7576416c2de39e9d444b9acfd546685a0b', 'scripts/work-graph-c5-live-gate.py': 'b252d0c1ac55e64caa9d8ed8b45402e0e8a6854227e4681b7ffe612eb5c7c3d5', 'scripts/work-graph-c5-executor.py': 'd9b9ad23eefaa62bb273970232dc5669ab40d465c6f9d5bf5f83b7048e8df1d8', 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-python312.json': '15e71318bfb65427e5f5bb49bd0a7e6f5cf4460618ef1b64d3d598b447646e97', 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-python312.json': 'c13127d28bf98d8ca192e6bb2de8be5fc9d515b9cef3d88319c45166528fe430', 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-execution-profile.json': '3e90519906504e432dd44094bc78e34b14e305c6a6907c07b3ad379829b5962c'})
R5_HOSTED_ORIGINS=types.MappingProxyType({'base_logical_key': 'fixtures/work-graph-c5-inputs/system-python312.json', 'base_actual_member': 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-python312.json', 'provider_actual_member': 'fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-python312.json'})
R5_HOSTED_PHYSICAL_HISTORY=types.MappingProxyType({'scripts/work-graph-c5-inputs.py': ('test-support/r5-c5-hosted-profile-history/source481e/scripts/work-graph-c5-inputs.py', 'dbe0eb5765a249b02f13f97c379a83da7b7a6c68ba2c8320100cd973381c2b6e'), 'scripts/work-graph-c5-provider-inputs.py': ('test-support/r5-c5-hosted-profile-history/source481e/scripts/work-graph-c5-provider-inputs.py', '34699698d49f10c854b6f831bf38b856adb84791bf848e26fc105a1f1687a776'), 'scripts/work-graph-c5-executor.py': ('test-support/r5-c5-hosted-profile-history/source481e/scripts/work-graph-c5-executor.py', 'ac9a7ea7f364c235aa1192a715a4c33c712bcd249275eb8bdce7064702a4bf4d')})

# Exact qualifier-population repair successor. Historical tuples keep their
# original bytes; this source revision changes no image or execution policy.
R5_QUALIFIER_REPAIR_SOURCE_REVISION='R5_HOSTED_UBUNTU24_QUALIFIER_REPAIR_SOURCE_20261106_V2'
R5_QUALIFIER_REPAIR_PINS=types.MappingProxyType(dict(R5_HOSTED_PINS,
    **{QUALIFIER:'cff5376a90dbffdd18e762234c59b62285d8a26d35a916243a085bcf99c48b4c'}))

# Exact current continuity-receiver successor; historical selections remain fixed.
R5_CONTINUITY_RECEIVER_SOURCE_REVISION='R5_HOSTED_UBUNTU24_CONTINUITY_RECEIVER_SOURCE_20261106_V3'
R5_CONTINUITY_RECEIVER_PINS=types.MappingProxyType(dict(R5_QUALIFIER_REPAIR_PINS,
    **{COMPILER:'0aa4572a03c7270c538b954d435569b882be59674c9d8275b002402cf9f8d78d'}))

# Exact inner-capture owner successor; all earlier revision tuples stay fixed.
R5_INNER_CAPTURE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_INNER_CAPTURE_SOURCE_20261107_V4'
R5_INNER_CAPTURE_PINS=types.MappingProxyType(dict(R5_CONTINUITY_RECEIVER_PINS,
    **{QUALIFIER:'79e3250a654abff1c5c326908875da1fea575686bdfb0c1a291c73bc525ed33b'}))

# Prospective correction; all historical selections and pins stay fixed.
R5_TEMPLATE_POPULATION_SOURCE_REVISION='R5_HOSTED_UBUNTU24_TEMPLATE_POPULATION_SOURCE_20261110_V5'
R5_TEMPLATE_POPULATION_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-template-population-execution-profile.json'
R5_TEMPLATE_POPULATION_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_INNER_CAPTURE_PINS.items() if name!=R5_HOSTED_EXECUTION_SELECTION},
    R5_TEMPLATE_POPULATION_EXECUTION_SELECTION:'96f64a192d0e91bda5d740d674c05329c5ef805ddf6cbe50b0fc6b87f30839fa'})


def validate_git_directory_selection_v1(selection):
    """Require a closed, internally consistent fixed clone-template inventory."""
    directories, files = selection['git_directories'], selection['git_files']
    if type(directories) is not dict or type(files) is not dict:
        raise ValueError('C5 clone template declaration is contradictory')
    for parent, names in directories.items():
        if (type(parent) is not str or not Path(parent).is_absolute()
                or '..' in Path(parent).parts or type(names) is not list
                or any(type(name) is not str for name in names)):
            raise ValueError('C5 clone template declaration is contradictory')
        children = [Path(child).name for child in (*directories, *files)
                    if Path(child).parent == Path(parent)]
        if names != sorted(set(children)) or len(children) != len(set(children)):
            raise ValueError('C5 clone template declaration is contradictory')


# Explicit prospective public refusal discriminator; no run authority.
R5_RUNTIME_DIRECTORY_REASON_SOURCE_REVISION='R5_HOSTED_UBUNTU24_RUNTIME_DIRECTORY_REASON_SOURCE_20261110_V6'
R5_RUNTIME_DIRECTORY_REASON_EXECUTOR_MEMBER='test-support/r5-runtime-directory-reason-source/work-graph-c5-executor.py'
R5_RUNTIME_DIRECTORY_REASON_EXECUTOR_SHA256='3a870369ca48a489348d27dc111faf29131f0026061ff703c693fe9297d46084'
R5_RUNTIME_DIRECTORY_REASON_PINS=types.MappingProxyType(dict(R5_TEMPLATE_POPULATION_PINS,
    **{EXECUTOR:R5_RUNTIME_DIRECTORY_REASON_EXECUTOR_SHA256}))


# Explicit source-only default ACL representation successor; no old tuple is rebound.
R5_RUNTIME_DEFAULT_ACL_SOURCE_REVISION='R5_HOSTED_UBUNTU24_RUNTIME_DEFAULT_ACL_SOURCE_20261110_V7'
R5_RUNTIME_DEFAULT_ACL_EXECUTOR_MEMBER='test-support/r5-runtime-default-acl-source/work-graph-c5-executor.py'
R5_RUNTIME_DEFAULT_ACL_EXECUTOR_SHA256='b2ca6122d61d3238c853fdbf1d1c6b23e7808b2dbd18e241d41e3b310c44145a'
R5_RUNTIME_DEFAULT_ACL_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-runtime-default-acl-execution-profile.json'
R5_RUNTIME_DEFAULT_ACL_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_RUNTIME_DIRECTORY_REASON_PINS.items() if name!=R5_TEMPLATE_POPULATION_EXECUTION_SELECTION},
    EXECUTOR:R5_RUNTIME_DEFAULT_ACL_EXECUTOR_SHA256,
    R5_RUNTIME_DEFAULT_ACL_EXECUTION_SELECTION:'94782c8c05f766d0cc0eeeb75d00352e9e5ff7fa1bd2e0968b5a580daff09256'})


# Prospective exact runtime-mode representation; earlier routes are unchanged.
R5_RUNTIME_DIRECTORY_MODE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_RUNTIME_DIRECTORY_MODE_SOURCE_20261110_V8'
R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_MEMBER='test-support/r5-runtime-directory-mode-source/work-graph-c5-executor.py'
R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_SHA256 = '5c74e75e6a88121918d0c254c5964f6efe950c09fcc5560ef698080254839b20'
R5_RUNTIME_DIRECTORY_MODE_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-runtime-directory-mode-execution-profile.json'
R5_RUNTIME_DIRECTORY_MODE_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_RUNTIME_DEFAULT_ACL_PINS.items() if name!=R5_RUNTIME_DEFAULT_ACL_EXECUTION_SELECTION},
    EXECUTOR:R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_SHA256,
    R5_RUNTIME_DIRECTORY_MODE_EXECUTION_SELECTION:'5a70e74151d2daa2813a7ee3b3ca1188a76ceb3d3354af01a35b30a1f1ecfaa0'})


# Exact current composed source; every earlier tuple remains historical.
R5_DG17_COMPOSED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG17_COMPOSED_SOURCE_20261112_V9'
R5_DG17_COMPOSED_COMPILER_SHA256='cfaea1e33fdbcdda6c883c0a1883673166f7feefedfd29d509f90288664ff7a6'
R5_DG17_COMPOSED_PINS=types.MappingProxyType(dict(R5_RUNTIME_DIRECTORY_MODE_PINS,
    **{COMPILER:R5_DG17_COMPOSED_COMPILER_SHA256}))
# Frozen V3-V8 compiler bytes are explicit physical history, not a fallback.
R5_CONTINUITY_COMPILER_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-continuity-compiler-history/e76-source/skills/implementaudit/scripts/compile-work-graph.py',
    '0aa4572a03c7270c538b954d435569b882be59674c9d8275b002402cf9f8d78d')})


# Explicit current builder successor; V9 above becomes historical. V1-V9 keep
# their original base bytes; only V10 selects the actual package builder.
R5_BUDGET5_BUILDER_SOURCE_REVISION='R5_HOSTED_UBUNTU24_BUDGET5_BUILDER_SOURCE_20261113_V10'
R5_BUDGET5_BUILDER_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-budget5-builder-python312.json'
R5_BUDGET5_BUILDER_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-budget5-builder-execution-profile.json'
R5_BUDGET5_BUILDER_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_DG17_COMPOSED_PINS.items()
       if name not in (R5_HOSTED_BASE_SELECTION,R5_RUNTIME_DIRECTORY_MODE_EXECUTION_SELECTION)},
    R5_BUDGET5_BUILDER_BASE_SELECTION:'5963c8779ebc1717fd120f44ab21b10386e86e3afe66c644526fe4cc9d7bbc26',
    R5_BUDGET5_BUILDER_EXECUTION_SELECTION:'31b973b68438ac28d72272677000a7c5d1091de5997c8ea63c3c2b6b7750cebe'})
R5_BUDGET5_BUILDER_ORIGINS=types.MappingProxyType(dict(R5_HOSTED_ORIGINS,base_actual_member=R5_BUDGET5_BUILDER_BASE_SELECTION))


# Explicit current compiler successor (DG17 owner temporary-directory closure);
# V10 above becomes historical. Only the compiler pin differs from V10.
R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG17_OWNER_TEMPORARY_SOURCE_20261114_V11'
R5_DG17_OWNER_TEMPORARY_COMPILER_SHA256='226f4897a5e8edd0ffe460426a9b2995cd5f2bcfb169b68978ae727d065f685b'
R5_DG17_OWNER_TEMPORARY_PINS=types.MappingProxyType(dict(R5_BUDGET5_BUILDER_PINS,
    **{COMPILER:R5_DG17_OWNER_TEMPORARY_COMPILER_SHA256}))
# Frozen V9-V10 compiler bytes are explicit physical history, not a fallback.
R5_DG17_COMPOSED_COMPILER_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-dg17-composed-compiler-history/8754-source/skills/implementaudit/scripts/compile-work-graph.py',
    R5_DG17_COMPOSED_COMPILER_SHA256)})


# Exact current native owner profile bindings; V11 remains a frozen source tuple.
R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_NATIVE_OWNER_PROFILE_SOURCE_20261120_V12'
R5_NATIVE_OWNER_PROFILE_COMPILER_SHA256='ac4cc4180b1d4225b36252080245c5afd6824aaae5624b784b06e49a763bf772'
R5_NATIVE_OWNER_PROFILE_PINS=types.MappingProxyType(dict(R5_DG17_OWNER_TEMPORARY_PINS,
    **{COMPILER:R5_NATIVE_OWNER_PROFILE_COMPILER_SHA256}))
R5_DG17_OWNER_TEMPORARY_COMPILER_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-native-owner-profile-history/14ed-source/skills/implementaudit/scripts/compile-work-graph.py',R5_DG17_OWNER_TEMPORARY_COMPILER_SHA256)})

# Source receiving only. The previous execution tuples still select their exact bytes.
R5_SCAN_REPAIRED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_VERIFIER_SCAN_REPAIRED_SOURCE_20261123_V13'
R5_SCAN_REGISTRY='scripts/verify-package.sh'
R5_SCAN_FINITE_LEAF='scripts/qualify-work-graph-finite-leaf.py'
R5_SCAN_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-scan-repaired-python312.json'
R5_SCAN_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-scan-repaired-execution-profile.json'
R5_SCAN_ORIGINS=types.MappingProxyType(dict(R5_BUDGET5_BUILDER_ORIGINS,base_actual_member=R5_SCAN_BASE_SELECTION))
R5_SCAN_REPAIRED_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_NATIVE_OWNER_PROFILE_PINS.items()
       if name not in (R5_BUDGET5_BUILDER_BASE_SELECTION, R5_BUDGET5_BUILDER_EXECUTION_SELECTION)},
    PREFIX:'ef1219bd75e1ba1926f2c6e4f2037a8cb74667562b571d2afa4bd9fcdcf2a21c',
    COMPILER:'d9fb8b1f2fb706afd688e59f1d186ee26aa75e1bef396d071e9b0ce4c700c576',
    R5_SCAN_REGISTRY:'ea132140d64d2714f5a54356c4b79cd05dd2b32017c38cd2307115adc7ec6978',
    R5_SCAN_FINITE_LEAF:'64d74527a8c0fd6ab2d809514baf06c314d274483698467b061946b2f13d724e',
    QUALIFIER:'05840b610fc4490aed9f825eca2f5ccb1caf1169137c4820c3c9f0e2a68d1046',
    R5_SCAN_BASE_SELECTION:'bdd38d50c9c261ebf0d28f335042317675ab9a59f6df8755a9221dedde516df4',
    R5_SCAN_EXECUTION_SELECTION:'558e5660c3de7452a9709d5f34c98c73fbfe4ff29ec40d2b640f64caf80751b7',
})
R5_SCAN_PHYSICAL_HISTORY=types.MappingProxyType({
    PREFIX:('test-support/r5-verifier-scan-history/v12-source/'+PREFIX,
            R5_NATIVE_OWNER_PROFILE_PINS[PREFIX]),
    COMPILER:('test-support/r5-verifier-scan-history/v12-source/'+COMPILER,
              R5_NATIVE_OWNER_PROFILE_COMPILER_SHA256),
    QUALIFIER:('test-support/r5-verifier-scan-history/v12-source/'+QUALIFIER,
               R5_NATIVE_OWNER_PROFILE_PINS[QUALIFIER]),
})
# Exact N07 source receiving successor; the repaired-registry V13 tuple is retained.
R5_N07_SOURCE_REVISION='R5_HOSTED_UBUNTU24_N07_COMPILER_SOURCE_20261123_V14'
R5_N07_COMPILER_SHA256='de1832e65a9298f3e58c3422194880a35989447b917efcb08c46edfe3b5d58d1'
R5_N07_PINS=types.MappingProxyType(dict(R5_SCAN_REPAIRED_PINS, **{COMPILER:R5_N07_COMPILER_SHA256}))
R5_N07_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-n07-compiler-history/v13-source/'+COMPILER,R5_SCAN_REPAIRED_PINS[COMPILER])})
# Exact Current-phase source receiving successor. V14 remains a frozen selection.
R5_CURRENT_PHASE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_CURRENT_PHASE_COMPILER_SOURCE_20261123_V15'
R5_CURRENT_PHASE_COMPILER_SHA256='f34de578db2a142557ded367cd3316a7f966302d825600ff1bfcffdbc27832bb'
R5_CURRENT_PHASE_PINS=types.MappingProxyType(dict(R5_N07_PINS, **{COMPILER:R5_CURRENT_PHASE_COMPILER_SHA256}))
R5_CURRENT_PHASE_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-current-phase-compiler-history/v14-source/'+COMPILER,R5_N07_COMPILER_SHA256)})

# Exact shared-successor receiving: DG17 compiler and the integrated finite-entry
# repair. V13-V15 keep their pinned finite-leaf bytes via retained history.
R5_SHARED_SUCCESSOR_SOURCE_REVISION='R5_HOSTED_UBUNTU24_SHARED_SUCCESSOR_SOURCE_20261123_V16'
R5_SHARED_SUCCESSOR_COMPILER_SHA256='f148ccad0e336c6d69b7a998e54cb35358be96c0736037daf873473f57239f76'
R5_SHARED_SUCCESSOR_FINITE_LEAF_SHA256='680696baac0d0e21f1968b000f08c4ff5a784e8c89725c1a1a875a566cf87c3e'
R5_SHARED_SUCCESSOR_PINS=types.MappingProxyType(dict(R5_CURRENT_PHASE_PINS, **{
    COMPILER:R5_SHARED_SUCCESSOR_COMPILER_SHA256,R5_SCAN_FINITE_LEAF:R5_SHARED_SUCCESSOR_FINITE_LEAF_SHA256}))
R5_SHARED_SUCCESSOR_PHYSICAL_HISTORY=types.MappingProxyType({
    COMPILER:('test-support/r5-shared-successor-c5-history/v15-source/'+COMPILER,R5_CURRENT_PHASE_COMPILER_SHA256),
    R5_SCAN_FINITE_LEAF:('test-support/r5-shared-successor-c5-history/v15-source/'+R5_SCAN_FINITE_LEAF,R5_SCAN_REPAIRED_PINS[R5_SCAN_FINITE_LEAF])})

# Exact final shared-successor receiving: DG17 compiler, DG16 builder profiles and
# the shared-successor repo-only builder. V16 keeps its exact members as history.
R5_FINAL_SUCCESSOR_SOURCE_REVISION='R5_HOSTED_UBUNTU24_FINAL_SUCCESSOR_SOURCE_20261123_V17'
R5_FINAL_SUCCESSOR_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-final-successor-python312.json'
R5_FINAL_SUCCESSOR_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-final-successor-execution-profile.json'
R5_FINAL_SUCCESSOR_ORIGINS=types.MappingProxyType(dict(R5_SCAN_ORIGINS,base_actual_member=R5_FINAL_SUCCESSOR_BASE_SELECTION))
R5_FINAL_SUCCESSOR_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_SHARED_SUCCESSOR_PINS.items()
       if name not in (R5_SCAN_BASE_SELECTION, R5_SCAN_EXECUTION_SELECTION)},
    COMPILER:'a5bcffee707e2853eb3d256ec19d3e0860d0993851d6b4e0d1e565de0e09837f',
    PREFIX:'2718a778af3db7f1d296078d88fc8ead229eae312828dc1e832279a931b79811',
    R5_SCAN_FINITE_LEAF:'4bebc37ed79dac58f395f901e3119f125180c08e249445cffa65813b9f6d5ab2',
    QUALIFIER:'e84ab863fa86e2550706db0518f358b654b912ce4e209943c2689860dfaa2679',
    R5_FINAL_SUCCESSOR_BASE_SELECTION:'daed0c51b9006ca1b2b4fc8ee824b39d793b70aa2e9b1692983ce4308f0536cb',
    R5_FINAL_SUCCESSOR_EXECUTION_SELECTION:'6032d5b45e34acc22e44ae571ab861f58837e79585f28f92e41fd8f73a7cf738',
})
R5_FINAL_SUCCESSOR_PHYSICAL_HISTORY=types.MappingProxyType({
    COMPILER:('test-support/r5-final-successor-c5-history/v16-source/'+COMPILER,R5_SHARED_SUCCESSOR_COMPILER_SHA256),
    PREFIX:('test-support/r5-shared-successor-prefix-history/v16-source/scripts/qualify-work-graph-prefix.py',R5_SCAN_REPAIRED_PINS[PREFIX]),
    R5_SCAN_FINITE_LEAF:('test-support/r5-final-successor-c5-history/v16-source/'+R5_SCAN_FINITE_LEAF,R5_SHARED_SUCCESSOR_FINITE_LEAF_SHA256),
    QUALIFIER:('test-support/r5-final-successor-c5-history/v16-source/'+QUALIFIER,R5_SCAN_REPAIRED_PINS[QUALIFIER])})

# Exact T14 receiving: only DG17's compiler differs from V17; V17 keeps its compiler.
R5_T14_SUCCESSOR_SOURCE_REVISION='R5_HOSTED_UBUNTU24_T14_SUCCESSOR_SOURCE_20261124_V18'
R5_T14_SUCCESSOR_COMPILER_SHA256='10a1f3f0275774b3eb71cc6a86bc32f29046716af2e4e4a0db1b099564b26ff3'
R5_T14_SUCCESSOR_PINS=types.MappingProxyType(dict(R5_FINAL_SUCCESSOR_PINS, **{COMPILER:R5_T14_SUCCESSOR_COMPILER_SHA256}))
R5_T14_SUCCESSOR_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-t14-successor-c5-history/v17-source/'+COMPILER,R5_FINAL_SUCCESSOR_PINS[COMPILER])})

# Exact 5S receiving: only DG17's compiler differs from V18; V18 keeps its compiler.
R5_5S_SUCCESSOR_SOURCE_REVISION='R5_HOSTED_UBUNTU24_5S_SUCCESSOR_SOURCE_20261124_V19'
R5_5S_SUCCESSOR_COMPILER_SHA256='b9c3fde1eab9b06266920064faa317bcc6897f9bcc4a2e143ff6f4175c745610'
R5_5S_SUCCESSOR_PINS=types.MappingProxyType(dict(R5_T14_SUCCESSOR_PINS, **{COMPILER:R5_5S_SUCCESSOR_COMPILER_SHA256}))
R5_5S_SUCCESSOR_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'test-support/r5-5s-successor-c5-history/v18-source/'+COMPILER,R5_T14_SUCCESSOR_PINS[COMPILER])})

# Exact sealed-capture receiving: only the DG16 qualifier differs from V19; V19 keeps its qualifier.
R5_SEALED_QUALIFIER_SOURCE_REVISION='R5_HOSTED_UBUNTU24_SEALED_QUALIFIER_SOURCE_20261124_V20'
R5_SEALED_QUALIFIER_SHA256='33b605d09c2e49ea0d3b64db5ecc0a97ae33cd0934dbbad4ebff34de1a1d15c8'
R5_SEALED_QUALIFIER_PINS=types.MappingProxyType(dict(R5_5S_SUCCESSOR_PINS, **{QUALIFIER:R5_SEALED_QUALIFIER_SHA256}))
R5_SEALED_QUALIFIER_PHYSICAL_HISTORY=types.MappingProxyType({QUALIFIER:(
    'test-support/r5-sealed-qualifier-c5-history/v19-source/'+QUALIFIER,R5_5S_SUCCESSOR_PINS[QUALIFIER])})

# Exact Stage-B receiving: DG17's compiler, DG18's builder pin (base-selection data) and
# the matching prefix/finite-leaf/qualifier builder profiles differ from V20; V20 keeps
# its compiler, prefix, finite leaf, qualifier and base/execution selections.
R5_STAGE_B_COMPILER_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_COMPILER_SOURCE_20261125_V21'
R5_STAGE_B_COMPILER_SHA256='e65f13db74a29b4e8773997465361676d75a99de1c9fe0dca889e86353caece2'
R5_STAGE_B_COMPILER_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-stage-b-compiler-python312.json'
R5_STAGE_B_COMPILER_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-stage-b-compiler-execution-profile.json'
R5_STAGE_B_COMPILER_ORIGINS=types.MappingProxyType(dict(R5_FINAL_SUCCESSOR_ORIGINS,base_actual_member=R5_STAGE_B_COMPILER_BASE_SELECTION))
R5_STAGE_B_COMPILER_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_SEALED_QUALIFIER_PINS.items()
       if name not in (R5_FINAL_SUCCESSOR_BASE_SELECTION, R5_FINAL_SUCCESSOR_EXECUTION_SELECTION)},
    COMPILER:R5_STAGE_B_COMPILER_SHA256,
    PREFIX:'9390df7ae1f02ca467fa6c5696c6df69ed452a99e999616d575c62e1fc19b0a4',
    R5_SCAN_FINITE_LEAF:'f5a1d7559686bff9cb0ffe706051b99a24f2de1d0cf873e1f774456773645305',
    QUALIFIER:'304cd722d27601ae5144605602ea0f9b814420a8fe1e7d8ba4b63bf32d9d4c8e',
    R5_STAGE_B_COMPILER_BASE_SELECTION:'0c804b674fb19d476f711176d337310d69c5aecc33a9a9b4a1ae97abdf7527cb',
    R5_STAGE_B_COMPILER_EXECUTION_SELECTION:'18d256a9bb7ccfd4ae2fbb155ba08415b0a4ad50aedade66f5babc7a58c4b4a3',
})
R5_STAGE_B_COMPILER_PHYSICAL_HISTORY=types.MappingProxyType({
    COMPILER:('test-support/r5-stage-b-compiler-c5-history/v20-source/'+COMPILER,R5_SEALED_QUALIFIER_PINS[COMPILER]),
    PREFIX:('test-support/r5-stage-b-compiler-c5-history/v20-source/'+PREFIX,R5_SEALED_QUALIFIER_PINS[PREFIX]),
    R5_SCAN_FINITE_LEAF:('test-support/r5-stage-b-compiler-c5-history/v20-source/'+R5_SCAN_FINITE_LEAF,R5_SEALED_QUALIFIER_PINS[R5_SCAN_FINITE_LEAF]),
    QUALIFIER:('test-support/r5-stage-b-compiler-c5-history/v20-source/'+QUALIFIER,R5_SEALED_QUALIFIER_PINS[QUALIFIER])})


# Retain V21's exact qualifier after the independently reviewed fixed-image repair.
# This is physical history only: no old tuple pin or source revision changes.
R5_RUNTIME_QUALIFIER_PHYSICAL_HISTORY=types.MappingProxyType({QUALIFIER:(
    'test-support/r5-runtime-qualifier-c5-history/v21-source/'+QUALIFIER,
    R5_STAGE_B_COMPILER_PINS[QUALIFIER])})

# One prospective finite runtime/source tuple from independently received canonical02.
# This changes no historical tuple and grants no runtime/host qualification.
R5_CANONICAL02_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_CANONICAL02_RUNTIME_SOURCE_20261126_V22'
R5_CANONICAL02_RUNTIME_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-stage-b-runtime-canonical02-python312.json'
R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-canonical02-python312.json'
R5_CANONICAL02_RUNTIME_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-stage-b-runtime-canonical02-execution-profile.json'
R5_CANONICAL02_RUNTIME_ORIGINS=types.MappingProxyType(dict(R5_STAGE_B_COMPILER_ORIGINS,
    base_actual_member=R5_CANONICAL02_RUNTIME_BASE_SELECTION,
    provider_actual_member=R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION))
R5_CANONICAL02_RUNTIME_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_STAGE_B_COMPILER_PINS.items()
       if name not in (R5_STAGE_B_COMPILER_BASE_SELECTION, R5_HOSTED_PROVIDER_SELECTION,
                       R5_STAGE_B_COMPILER_EXECUTION_SELECTION)},
    QUALIFIER:'b5a3fb17b1be72ead4168d965403d93a1127c2367a7c54876cc89bebe6c760e0',
    R5_CANONICAL02_RUNTIME_BASE_SELECTION:'f21789841d1e46d27e0779d8de6a829480d5de8e8e5c640e92da20831add1097',
    R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION:'98b87d682d44b5b1eb1ead511f9aadc00ce8b0b62f1123d734eec8cb544a3afc',
    R5_CANONICAL02_RUNTIME_EXECUTION_SELECTION:'4e189d83d7c1254953f56458cb063ab4e1dce03908dbcee9e7c5f5181dc0cce7',
})


# One separate, finite whole tuple measured by host02; V22 remains unchanged.
# This is source selection only. Root adoption and actual full acquisition are
# independent predicates; no image wildcard, per-file alternatives or retry.
R5_HOST02_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_HOST02_RUNTIME_SOURCE_20261126_V23'
R5_HOST02_RUNTIME_BASE_SELECTION=R5_CANONICAL02_RUNTIME_BASE_SELECTION
R5_HOST02_RUNTIME_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-host02-python312.json'
R5_HOST02_RUNTIME_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-stage-b-runtime-host02-execution-profile.json'
R5_HOST02_RUNTIME_ORIGINS=types.MappingProxyType(dict(R5_CANONICAL02_RUNTIME_ORIGINS,
    provider_actual_member=R5_HOST02_RUNTIME_PROVIDER_SELECTION))
R5_HOST02_RUNTIME_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_CANONICAL02_RUNTIME_PINS.items()
       if name not in (R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION,
                       R5_CANONICAL02_RUNTIME_EXECUTION_SELECTION)},
    R5_HOST02_RUNTIME_PROVIDER_SELECTION:'7cc202521ecd4da4cfc51bc48714c2f4618ebfc0ff375b19dcf1dd665b7520a8',
    R5_HOST02_RUNTIME_EXECUTION_SELECTION:'da81a9794e05a4614bbb8961eb5d117ff0d92c17ec40d0409460b9c2fdc2beac',
})


# Separate finite whole tuple measured on image23; V22/V23 remain unchanged.
# Source selection only: actual receiving, Root adoption and full acquisition
# remain independent predicates. No wildcard, per-file alternatives or retry.
R5_IMAGE23_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_IMAGE23_RUNTIME_SOURCE_20261126_V24'
R5_IMAGE23_RUNTIME_BASE_SELECTION=R5_HOST02_RUNTIME_BASE_SELECTION
R5_IMAGE23_RUNTIME_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-python312.json'
R5_IMAGE23_RUNTIME_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-stage-b-runtime-image23-execution-profile.json'
R5_IMAGE23_RUNTIME_ORIGINS=types.MappingProxyType(dict(R5_HOST02_RUNTIME_ORIGINS,
    provider_actual_member=R5_IMAGE23_RUNTIME_PROVIDER_SELECTION))
R5_IMAGE23_RUNTIME_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_HOST02_RUNTIME_PINS.items()
       if name not in (R5_HOST02_RUNTIME_PROVIDER_SELECTION,
                       R5_HOST02_RUNTIME_EXECUTION_SELECTION)},
    R5_IMAGE23_RUNTIME_PROVIDER_SELECTION:'76c3dd9b867ec273d67b43c0e5b5de48dec21a0a8ba9dc8758f1e9978fbe568f',
    R5_IMAGE23_RUNTIME_EXECUTION_SELECTION:'fc41180a291cdaac01cdd0827b27bb4113593adcc0a3711e0cf10b808852ef57',
})


# Separate exact cache02 selection from genuine diagnostic02; V24 stays unchanged.
# Source selection only. The other eleven pins and complete runtime obligations
# need fresh acquisition; no historical equivalence, alternatives or auto-adoption.
R5_IMAGE23_CACHE02_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_IMAGE23_CACHE02_RUNTIME_SOURCE_20261128_V25'
R5_IMAGE23_CACHE02_RUNTIME_BASE_SELECTION=R5_IMAGE23_RUNTIME_BASE_SELECTION
R5_IMAGE23_CACHE02_RUNTIME_PROVIDER_SELECTION='fixtures/work-graph-c5-inputs/package-r5-hosted-single-copy-image23-cache02-python312.json'
R5_IMAGE23_CACHE02_RUNTIME_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-stage-b-runtime-image23-cache02-execution-profile.json'
R5_IMAGE23_CACHE02_RUNTIME_ORIGINS=types.MappingProxyType(dict(R5_IMAGE23_RUNTIME_ORIGINS,
    provider_actual_member=R5_IMAGE23_CACHE02_RUNTIME_PROVIDER_SELECTION))
R5_IMAGE23_CACHE02_RUNTIME_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_IMAGE23_RUNTIME_PINS.items()
       if name not in (R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                       R5_IMAGE23_RUNTIME_EXECUTION_SELECTION)},
    R5_IMAGE23_CACHE02_RUNTIME_PROVIDER_SELECTION:'554a286646d6d0c349754404a85e78cda4cf441520673ad0ddb28b6a26452271',
    R5_IMAGE23_CACHE02_RUNTIME_EXECUTION_SELECTION:'74aae3fff5c7b9d13ba68b2aa93d6dc92f9007d2bed32d13b6e5355bf91a41f9',
})


# Exact entropy-source successors; the V24/V25 fixture tuples remain frozen.
# Old revisions keep their physical executor. These new routes grant no runtime
# qualification or Root admission and retain the original acquisition gates.
R5_HOSTED_ENTROPY_EXECUTOR_MEMBER='test-support/r5-hosted-entropy-selection-source/work-graph-c5-executor.py'
R5_HOSTED_ENTROPY_EXECUTOR_SHA256='2ea74c9efc58c014cd260eb76d22264457d421ba51959fc77a8f718f165ea846'
R5_IMAGE23_ENTROPY_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_IMAGE23_ENTROPY_RUNTIME_SOURCE_20261128_V26'
R5_IMAGE23_ENTROPY_RUNTIME_PINS=types.MappingProxyType({
    **R5_IMAGE23_RUNTIME_PINS,
    EXECUTOR:R5_HOSTED_ENTROPY_EXECUTOR_SHA256,
})
R5_IMAGE23_CACHE02_ENTROPY_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_IMAGE23_CACHE02_ENTROPY_RUNTIME_SOURCE_20261128_V27'
R5_IMAGE23_CACHE02_ENTROPY_RUNTIME_PINS=types.MappingProxyType({
    **R5_IMAGE23_CACHE02_RUNTIME_PINS,
    EXECUTOR:R5_HOSTED_ENTROPY_EXECUTOR_SHA256,
})


# Additive namespace-ACL readback successor; V26/V27 retain their exact owners.
# This selection changes no runtime fixture or qualification/admission gate.
R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER='test-support/r5-hosted-acl-namespace-source/work-graph-c5-executor.py'
R5_HOSTED_ACL_NAMESPACE_EXECUTOR_SHA256='7fa9c0f0641b587cde4472bcf084d3cde5b63c16fc131d8f7d6a3e1648c6d182'
R5_IMAGE23_ACL_NAMESPACE_RUNTIME_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_IMAGE23_ACL_NAMESPACE_RUNTIME_SOURCE_20261129_V28'
R5_IMAGE23_ACL_NAMESPACE_RUNTIME_PINS=types.MappingProxyType({
    **R5_IMAGE23_ENTROPY_RUNTIME_PINS,
    EXECUTOR:R5_HOSTED_ACL_NAMESPACE_EXECUTOR_SHA256,
})


# F changes the composed compiler (M11) and completion reader (B03).
# Keep V28's exact runtime files and policy. This row selects source only.
R5_F_CURRENT_SOURCE_REVISION='R5_HOSTED_UBUNTU24_STAGE_B_IMAGE23_ACL_CURRENT_F_SOURCE_20261130_V29'
R5_F_CURRENT_PINS=types.MappingProxyType({
    **R5_IMAGE23_ACL_NAMESPACE_RUNTIME_PINS,
    COMPILER:'4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265',
    COMPLETION:'76ca102835bc6e766556e4241822d80d5aa5b5b2a18195feb6631edefdd80038',
})



# Revision 6 changes the producer program. V29 remains bound to its old builder.
R5_BUDGET6_SOURCE_REVISION='R5_HOSTED_UBUNTU24_BUDGET6_BUILDER_SOURCE_20261202_V30'
R5_BUDGET6_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-budget6-python312.json'
R5_BUDGET6_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-budget6-execution-profile.json'
R5_BUDGET6_ORIGINS=types.MappingProxyType(dict(R5_IMAGE23_RUNTIME_ORIGINS,
    base_actual_member=R5_BUDGET6_BASE_SELECTION))
R5_BUDGET6_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_F_CURRENT_PINS.items()
       if name not in (R5_IMAGE23_RUNTIME_BASE_SELECTION,R5_IMAGE23_RUNTIME_EXECUTION_SELECTION)},
    R5_BUDGET6_BASE_SELECTION:'e1d1799a85c893ab67f009ac717c972f99b662eb57c5a002d329491266b04a19',
    R5_BUDGET6_EXECUTION_SELECTION:'469527f75137181937ffe24af1d0edb1511a453d7cb39d2b8c6fbfbd4f643ce5',
})

# The materializer changes the builder only. Retain V30 for its original source.
R5_ROUTE_REF_SOURCE_REVISION='R5_HOSTED_UBUNTU24_ROUTE_REF_BUILDER_SOURCE_20261203_V31'
R5_ROUTE_REF_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-route-ref-python312.json'
R5_ROUTE_REF_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-route-ref-execution-profile.json'
R5_ROUTE_REF_ORIGINS=types.MappingProxyType(dict(R5_IMAGE23_RUNTIME_ORIGINS,
    base_actual_member=R5_ROUTE_REF_BASE_SELECTION))
R5_ROUTE_REF_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_F_CURRENT_PINS.items()
       if name not in (R5_IMAGE23_RUNTIME_BASE_SELECTION,R5_IMAGE23_RUNTIME_EXECUTION_SELECTION)},
    R5_ROUTE_REF_BASE_SELECTION:'2182be9176336b1a0dbd57436d1a2b78d612575234a262497b1d6a110750df09',
    R5_ROUTE_REF_EXECUTION_SELECTION:'8b64f57e41dbcb0f506f0a0cc764eee46db96b5c734f6fa2e1d00f4c504c1d1e',
})

# DG18 advances only the compiler's window-clock source closure.
# V29-V31 keep their exact compiler; runtime and provider selections stay fixed.
R5_DG18_WINDOW_CLOCK_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_WINDOW_CLOCK_SOURCE_20261203_V32'
R5_DG18_WINDOW_CLOCK_PINS=types.MappingProxyType({
    **R5_ROUTE_REF_PINS,
    COMPILER:'ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2',
})
R5_DG18_WINDOW_CLOCK_PHYSICAL_HISTORY=types.MappingProxyType({COMPILER:(
    'fixtures/work-graph-c5-inputs/r5-current-f-compiler-v29-v31.py.txt',
    '4870ebd8f3b223af65962cf11c01f7264780f8d751845fa302b9dfd6f64f2265')})

R5_DG18_PRINCIPAL_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_PRINCIPAL_SOURCE_20261204_V33'
R5_DG18_PRINCIPAL_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-principal-python312.json'
R5_DG18_PRINCIPAL_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-principal-execution-profile.json'
R5_DG18_PRINCIPAL_ORIGINS=types.MappingProxyType(dict(R5_ROUTE_REF_ORIGINS,base_actual_member=R5_DG18_PRINCIPAL_BASE_SELECTION))
R5_DG18_PRINCIPAL_PINS=types.MappingProxyType({
    **{n:h for n,h in R5_DG18_WINDOW_CLOCK_PINS.items() if n not in (R5_ROUTE_REF_BASE_SELECTION,R5_ROUTE_REF_EXECUTION_SELECTION)},
    R5_DG18_PRINCIPAL_BASE_SELECTION:'4bd8533f356e847365be044125c8175f411eaba50cefffee503a4d98f5bda661',
    R5_DG18_PRINCIPAL_EXECUTION_SELECTION:'5b89ce54c836db5a548bc813d137ade0b484b4853609fa00c6c40523fc7dc22d',
    COMPILER:'ff2458f552e88c0220a9adaac441819521b36eafed7f660b4e7352caa300e8af',
})

R5_DG18_NAMED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_NAMED_SOURCE_20261204_V34'
R5_DG18_NAMED_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-named-python312.json'
R5_DG18_NAMED_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-named-execution-profile.json'
R5_DG18_NAMED_ORIGINS=types.MappingProxyType(dict(R5_ROUTE_REF_ORIGINS,base_actual_member=R5_DG18_NAMED_BASE_SELECTION))
R5_DG18_NAMED_PINS=types.MappingProxyType({
    **{n:h for n,h in R5_DG18_WINDOW_CLOCK_PINS.items() if n not in (R5_ROUTE_REF_BASE_SELECTION,R5_ROUTE_REF_EXECUTION_SELECTION)},
    R5_DG18_NAMED_BASE_SELECTION:'679a8dbc698e1e642d701f1168871cc22c574913d6669c01a5e9fa702c36c677',
    R5_DG18_NAMED_EXECUTION_SELECTION:'f0e72b7b0bda786d748e9870bd16824851a4936bc16c5a56d1ad981bb6029b00',
    COMPILER:'4c1cbb6e45e6894824be5efb092470c9a39874ded35e7ff99abb2e9f1bd17d98',
})

# Exact compiler representation successor; V34 retains its original source tuple.
R5_DG18_COMPILER_BOUND_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_COMPILER_BOUND_SOURCE_20261204_V35'
R5_DG18_COMPILER_BOUND_PINS=types.MappingProxyType({
    **R5_DG18_NAMED_PINS,
    COMPILER:'a3f7f67b9fc0c72d9876e0bb0103ba6b5f6235072b60539cde466c6e468c4c67',
})

# OPEN_VERIFIED binds the exact builder and compiler dependency successors.
# V34/V35 keep their source tuples; provider, runtime and authority stay fixed.
# This distinctly named source successor does not select SSS_PACKAGE.
R5_DG18_OPEN_VERIFIED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_OPEN_VERIFIED_SOURCE_20261205_V36'
R5_DG18_OPEN_VERIFIED_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-open-verified-python312.json'
R5_DG18_OPEN_VERIFIED_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-open-verified-execution-profile.json'
R5_DG18_OPEN_VERIFIED_ORIGINS=types.MappingProxyType(dict(R5_DG18_NAMED_ORIGINS,
    base_actual_member=R5_DG18_OPEN_VERIFIED_BASE_SELECTION))
R5_DG18_OPEN_VERIFIED_PINS=types.MappingProxyType({
    **{n:h for n,h in R5_DG18_COMPILER_BOUND_PINS.items()
       if n not in (R5_DG18_NAMED_BASE_SELECTION,R5_DG18_NAMED_EXECUTION_SELECTION)},
    R5_DG18_OPEN_VERIFIED_BASE_SELECTION:'bea27dc34433a0b9f49c4ddcc14b04988137fb7906b6445fea7d3c3e6381a483',
    R5_DG18_OPEN_VERIFIED_EXECUTION_SELECTION:'2bb34952f132f4060ed0a0659cbd63c95b0bcd7dcb893d8c2e75fbac2ed4b890',
    COMPILER:'bc55d4ac376258ad2161e6b06a8b01f2f313ace7af19fbed90f33f1b253fd157',
})

# SSS changes only the package input policy. V31 remains its frozen source.
# V32-V35 belong to the independently developed DG18 branch, not this tuple.
R5_SSS_PACKAGE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_SSS_PACKAGE_SOURCE_20261205_V36'
R5_SSS_PACKAGE_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-sss-package-python312.json'
R5_SSS_PACKAGE_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-sss-package-execution-profile.json'
R5_SSS_PACKAGE_ORIGINS=types.MappingProxyType(dict(R5_ROUTE_REF_ORIGINS,
    base_actual_member=R5_SSS_PACKAGE_BASE_SELECTION))
R5_SSS_PACKAGE_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_ROUTE_REF_PINS.items()
       if name not in (R5_ROUTE_REF_BASE_SELECTION,R5_ROUTE_REF_EXECUTION_SELECTION)},
    R5_SSS_PACKAGE_BASE_SELECTION:'e697258a9c72ae28f51a71faba8a4d9b719a2add2135c12f0140e2c40a82d243',
    R5_SSS_PACKAGE_EXECUTION_SELECTION:'c3fa9c91ed38c68f614ff8e27df3aaa8d5482a3d1e10f8ee37e3c85e84ebcb95',
})

# BWP retains SSS's producer/runtime policy and selects only its two changed
# source consumers. V36 and every earlier tuple keep their original meaning.
R5_BWP_UNRESOLVED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_BWP_UNRESOLVED_SOURCE_20261206_V37'
R5_BWP_UNRESOLVED_PINS=types.MappingProxyType({
    **R5_SSS_PACKAGE_PINS,
    COMPILER:'bc097f0ad4e27fbca90272f91f0f0d57cda7c24dbb7425344ce0a85e657ef847',
    COMPLETION:'8bd3a8db727180a6abb3867023700be67b80b7f43a4b1c43fdf8fe5f33931672',
})

# The metadata correction changes the builder and wrapper. Its own selectors
# retain V37's source/runtime policy; every historical producer tuple is frozen.
R5_TRIFECTA_METADATA_SOURCE_REVISION='R5_HOSTED_UBUNTU24_TRIFECTA_METADATA_SOURCE_20261206_V38'
R5_TRIFECTA_METADATA_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-trifecta-metadata-python312.json'
R5_TRIFECTA_METADATA_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-trifecta-metadata-execution-profile.json'
R5_TRIFECTA_METADATA_ORIGINS=types.MappingProxyType(dict(R5_SSS_PACKAGE_ORIGINS,
    base_actual_member=R5_TRIFECTA_METADATA_BASE_SELECTION))
R5_TRIFECTA_METADATA_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_BWP_UNRESOLVED_PINS.items()
       if name not in (R5_SSS_PACKAGE_BASE_SELECTION,R5_SSS_PACKAGE_EXECUTION_SELECTION)},
    R5_TRIFECTA_METADATA_BASE_SELECTION:'1d21d35ccdca8064dfb13cfb7236e1c1614e41e44307b031a0650f5c8054ce42',
    R5_TRIFECTA_METADATA_EXECUTION_SELECTION:'844db84a2f0d6cf59cdc5aaffb342c3bd2f8cc51e26fa094a0a2543277ba630d',
})

# Actual DG18/BWP/metadata composition; all preceding tuples remain frozen.
R5_DG18_FINAL_COMPOSED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_FINAL_COMPOSED_SOURCE_20261206_V39'
R5_DG18_FINAL_COMPOSED_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-final-composed-python312.json'
R5_DG18_FINAL_COMPOSED_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-final-composed-execution-profile.json'
R5_DG18_FINAL_COMPOSED_ORIGINS=types.MappingProxyType(dict(R5_TRIFECTA_METADATA_ORIGINS,
    base_actual_member=R5_DG18_FINAL_COMPOSED_BASE_SELECTION))
R5_DG18_FINAL_COMPOSED_PINS=types.MappingProxyType({
    **{n:h for n,h in R5_TRIFECTA_METADATA_PINS.items()
       if n not in (R5_TRIFECTA_METADATA_BASE_SELECTION,R5_TRIFECTA_METADATA_EXECUTION_SELECTION)},
    R5_DG18_FINAL_COMPOSED_BASE_SELECTION:'2255433077278924679fe2af2fab6729598941f4401962f17cf32a3d26ec0ba0',
    R5_DG18_FINAL_COMPOSED_EXECUTION_SELECTION:'954c032ed6abe6293b714e8499dd5494f6228aca119c2c63959599f4fed09f3a',
    COMPILER:'0b60c0a66266c962d81fd0d242917fbe64e1413ef0ab4fe35860a384566e1895',
})

# Claim Git scope successor; V39 source and producer selections remain frozen.
R5_DG18_CLAIM_SCOPE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_CLAIM_SCOPE_SOURCE_20261206_V40'
R5_DG18_CLAIM_SCOPE_PINS=types.MappingProxyType({
    **R5_DG18_FINAL_COMPOSED_PINS,
    COMPILER:'0c236b6238df7c98edf3ec6a3f16522dbf3c63e8a041677a999949cb8cd44567',
})

# R0007 changes the current compiler's source closure only. V38 is frozen.
R5_R0007_RECURRENCE_SOURCE_REVISION='R5_HOSTED_UBUNTU24_R0007_RECURRENCE_SOURCE_20261206_V41'
R5_R0007_RECURRENCE_PINS=types.MappingProxyType({
    **R5_TRIFECTA_METADATA_PINS,
    COMPILER:'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b',
})

# R0010 changes only the release wrapper's producer identity. V38 and V41
# retain their exact selectors; the current compiler and runtime stay fixed.
R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION='R5_HOSTED_UBUNTU24_R0010_RELEASE_IDENTITY_SOURCE_20261207_V42'
R5_R0010_RELEASE_IDENTITY_BASE_SELECTION='fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-r0010-release-identity-python312.json'
R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION='fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-r0010-release-identity-execution-profile.json'
R5_R0010_RELEASE_IDENTITY_ORIGINS=types.MappingProxyType(dict(R5_TRIFECTA_METADATA_ORIGINS,
    base_actual_member=R5_R0010_RELEASE_IDENTITY_BASE_SELECTION))
R5_R0010_RELEASE_IDENTITY_PINS=types.MappingProxyType({
    **{name:pin for name,pin in R5_R0007_RECURRENCE_PINS.items()
       if name not in (R5_TRIFECTA_METADATA_BASE_SELECTION,R5_TRIFECTA_METADATA_EXECUTION_SELECTION)},
    R5_R0010_RELEASE_IDENTITY_BASE_SELECTION:'99d9dee2640d136e99d86b7bccc312701c5e922e7951cc33c6161a26a253d11f',
    R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION:'fcce82e71d9a3c0157404634901721522fb3587329a365441c0fcf3d30319f70',
})


# Commission03 changes only current compiler source identity; V41/V42 remain frozen.
R5_COMMISSION03_CLOSURE_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_COMMISSION03_CLOSURE_SOURCE_20261208_V43'
R5_COMMISSION03_CLOSURE_PINS = types.MappingProxyType({
    **R5_R0010_RELEASE_IDENTITY_PINS,
    COMPILER: '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8',
})
R5_PRE_COMMISSION03_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({'skills/implementaudit/scripts/compile-work-graph.py': ('test-support/r5-commission03-source-history/main40935/skills/implementaudit/scripts/compile-work-graph.py', 'b418381a01bac059427ecb4c14fcb0444a6216341f3f0144f0b788f873cae20b')})

# DG18 claim-scope and delivered R0007 composition; V40 and V41 remain frozen.
R5_DG18_R0007_COMBINED_SOURCE_REVISION='R5_HOSTED_UBUNTU24_DG18_R0007_COMBINED_SOURCE_20261207_V42'
R5_DG18_R0007_COMBINED_PINS=types.MappingProxyType({
    **R5_DG18_CLAIM_SCOPE_PINS,
    COMPILER:'f30a5551d4edef57fcd642fbc0c784b17dcf76bdba447d870008e7090bf240c4',
})

# Additive source successor; every previous C5 subject remains unchanged.
R5_DG18_COMPLEMENTARY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_COMPLEMENTARY_SOURCE_20261208_V44'
R5_DG18_COMPLEMENTARY_PINS = types.MappingProxyType({
    **R5_COMMISSION03_CLOSURE_PINS,
    COMPILER: '3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9',
})
R5_DG18_COMPLEMENTARY_PRIOR_COMMISSION03_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({COMPILER: ('test-support/r5-dg18-complementary-source-history/main-e412/skills/implementaudit/scripts/compile-work-graph.py', '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8')})

# Additive compatibility composition; all V44 and earlier source tuples stay frozen.
R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_NATIVE_COMPATIBILITY_SOURCE_20261209_V45'
R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-native-compatibility-python312.json'
R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-native-compatibility-execution-profile.json'
R5_DG18_NATIVE_COMPATIBILITY_ORIGINS = types.MappingProxyType(dict(
    R5_R0010_RELEASE_IDENTITY_ORIGINS,
    base_actual_member=R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION))
R5_DG18_NATIVE_COMPATIBILITY_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_COMPLEMENTARY_PINS.items()
       if name not in (R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,
                       R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION)},
    R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION: '808a3b91c3cee7f61faa6d3c73e41e11ee45430fc9c86a6437d6c32961aea5ba',
    R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION: '8295f66815ee33927487b9fc5d9b7bba076f135b30d8543f021c6c19f079bb98',
    COMPILER: 'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05',
})
R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-native-compatibility-source-history/97c075fa/skills/implementaudit/scripts/compile-work-graph.py', '3ade38885a7592a32a494f7a6a85c965e00eb170b485fff48ed987df45cbb7d9'),
})


# Additive V46: exact V45 selectors and origins; only the compiler pin changes.
R5_DG18_MANAGED_NAMED_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_MANAGED_NAMED_SOURCE_20261209_V46'
R5_DG18_MANAGED_NAMED_PINS = types.MappingProxyType({
    **R5_DG18_NATIVE_COMPATIBILITY_PINS,
    COMPILER: '5ed3c08caf345bdc71d78bb6cdd9d538b8632ce877d993f659d17070aa4498ca',
})
R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-managed-named-source-history/77dd1286/skills/implementaudit/scripts/compile-work-graph.py', 'e6571fee9d11b39930ebdab9dd2e39ee639852cc6c5c541f1b4295d2984d9b05'),
})

# Additive V47: real-host source closure; all V46 and earlier selectors stay frozen.
R5_DG18_REALHOST_0175_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_REALHOST_0175_SOURCE_20261209_V47'
R5_DG18_REALHOST_0175_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-realhost-0175-python312.json'
R5_DG18_REALHOST_0175_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-realhost-0175-execution-profile.json'
R5_DG18_REALHOST_0175_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_REALHOST_0175_BASE_SELECTION))
R5_DG18_REALHOST_0175_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_REALHOST_0175_BASE_SELECTION: '03f3bfe67420a6cc6da947fef5dce2bdfdd2d4b9f48e3073af2a4c611264756d',
    R5_DG18_REALHOST_0175_EXECUTION_SELECTION: '633b0e739572b19930ef305e13131374928f0dcb174d9d7c31fa830331bd0cf4',
    COMPILER: '99be7be3d8bf116817401ae8feb7dc4837a7d51e054179a6fcd41aa9a1bcaa68',
})
R5_DG18_REALHOST_0175_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-realhost-0175-source-history/1d0c448d/skills/implementaudit/scripts/compile-work-graph.py', '5ed3c08caf345bdc71d78bb6cdd9d538b8632ce877d993f659d17070aa4498ca'),
})

# Additive V48: final output admission; all V47 and earlier selectors stay frozen.
R5_DG18_FINAL_ADMISSION_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_FINAL_ADMISSION_SOURCE_20261209_V48'
R5_DG18_FINAL_ADMISSION_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-final-admission-python312.json'
R5_DG18_FINAL_ADMISSION_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-final-admission-execution-profile.json'
R5_DG18_FINAL_ADMISSION_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_FINAL_ADMISSION_BASE_SELECTION))
R5_DG18_FINAL_ADMISSION_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_FINAL_ADMISSION_BASE_SELECTION: 'e9f2682002e8eb2d4868f7f3819e887cdea5776f9e1ba69ffb85eef92a29cd04',
    R5_DG18_FINAL_ADMISSION_EXECUTION_SELECTION: 'b5a22824d3d9f9c66158afcf2ae436b1a4d6406504dd3839f08ba0040f82c9d6',
    COMPILER: '5edd9621349eecc7e47a99cbf8a365f39ae08564c9c1c9761bead60381c45073',
})
R5_DG18_FINAL_ADMISSION_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-final-admission-source-history/3b6bb0ce/skills/implementaudit/scripts/compile-work-graph.py', '99be7be3d8bf116817401ae8feb7dc4837a7d51e054179a6fcd41aa9a1bcaa68'),
})

# Additive V49: ordinary progress; all V48 and earlier selectors stay frozen.
R5_DG18_ORDINARY_PROGRESS_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_ORDINARY_PROGRESS_SOURCE_20261210_V49'
R5_DG18_ORDINARY_PROGRESS_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-ordinary-progress-python312.json'
R5_DG18_ORDINARY_PROGRESS_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-ordinary-progress-execution-profile.json'
R5_DG18_ORDINARY_PROGRESS_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_ORDINARY_PROGRESS_BASE_SELECTION))
R5_DG18_ORDINARY_PROGRESS_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_ORDINARY_PROGRESS_BASE_SELECTION: 'cc5971415722624ac62d43b2ee610ef184a96d9a98dea07668b93a390359bd8d',
    R5_DG18_ORDINARY_PROGRESS_EXECUTION_SELECTION: '60157d00cb8d4804b197bd8018c03dc62b88a8aebb12b5ef3b3bf61a46a683ae',
    COMPILER: 'cace97a07b0de7b12a3b8ef5e9bfe5d82e48587561d2252c9dde517dd50f721e',
})
R5_DG18_ORDINARY_PROGRESS_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-ordinary-progress-source-history/7a56b41a/skills/implementaudit/scripts/compile-work-graph.py', '5edd9621349eecc7e47a99cbf8a365f39ae08564c9c1c9761bead60381c45073'),
})

# Additive V50: typed continuity; all V49 and earlier selectors stay frozen.
R5_DG18_TYPED_CONTINUITY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_TYPED_CONTINUITY_SOURCE_20261210_V50'
R5_DG18_TYPED_CONTINUITY_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-typed-continuity-python312.json'
R5_DG18_TYPED_CONTINUITY_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-typed-continuity-execution-profile.json'
R5_DG18_TYPED_CONTINUITY_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_TYPED_CONTINUITY_BASE_SELECTION))
R5_DG18_TYPED_CONTINUITY_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_TYPED_CONTINUITY_BASE_SELECTION: 'c64766ea4d4d5356f6057fc04df201ab2d33c3e8b485e8b79846d5a9b55842dd',
    R5_DG18_TYPED_CONTINUITY_EXECUTION_SELECTION: '70fa7ceb20ec50f57e18b9911d1d9ee0ecce699c7aa4d22594fb86f639f3e1da',
    COMPILER: '80180001b136971b19de2f06c4dc6274297384e564ffde802f316e9d94f22773',
})
R5_DG18_TYPED_CONTINUITY_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-typed-continuity-source-history/1d9210df/skills/implementaudit/scripts/compile-work-graph.py', 'cace97a07b0de7b12a3b8ef5e9bfe5d82e48587561d2252c9dde517dd50f721e'),
})

# Additive V51: selected action; all V50 and earlier selectors stay frozen.
R5_DG18_SELECTED_ACTION_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_SELECTED_ACTION_SOURCE_20261210_V51'
R5_DG18_SELECTED_ACTION_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-selected-action-python312.json'
R5_DG18_SELECTED_ACTION_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-selected-action-execution-profile.json'
R5_DG18_SELECTED_ACTION_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_SELECTED_ACTION_BASE_SELECTION))
R5_DG18_SELECTED_ACTION_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_SELECTED_ACTION_BASE_SELECTION: '53933ad2956ceef2cf8e8ee4e78f17015f763a186f0d4f8bf94d7cceac492f0c',
    R5_DG18_SELECTED_ACTION_EXECUTION_SELECTION: 'cf484235741b9adbe1f9a81ca67527d7ebccabe7fbbd79304671b1cf95860624',
    COMPILER: '7cb1b6f0e3685a36ce61ca788c1101ccd6f3cc69c568c0731dc9955f2f5bdd83',
})
R5_DG18_SELECTED_ACTION_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-selected-action-source-history/f1b7844b/skills/implementaudit/scripts/compile-work-graph.py', '80180001b136971b19de2f06c4dc6274297384e564ffde802f316e9d94f22773'),
})

# Additive V52: serial archive; all V51 and earlier selectors stay frozen.
R5_DG18_SERIAL_ARCHIVE_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_SERIAL_ARCHIVE_SOURCE_20261210_V52'
R5_DG18_SERIAL_ARCHIVE_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-serial-archive-python312.json'
R5_DG18_SERIAL_ARCHIVE_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-serial-archive-execution-profile.json'
R5_DG18_SERIAL_ARCHIVE_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_SERIAL_ARCHIVE_BASE_SELECTION))
R5_DG18_SERIAL_ARCHIVE_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_SERIAL_ARCHIVE_BASE_SELECTION: '3a2d3dbe51c575027eaf71b58aefd8a2d28fb73bcbf03370c5957b58d1c4b65b',
    R5_DG18_SERIAL_ARCHIVE_EXECUTION_SELECTION: '5ef56634646f59a03af762b810e347a045a3db99780cd9abd94835c3419f254f',
    COMPILER: '418f958aaeef3f6390d20f557523288197cb54f1bf7c84489acfe701e5e29015',
})
R5_DG18_SERIAL_ARCHIVE_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-serial-archive-source-history/f49be287/skills/implementaudit/scripts/compile-work-graph.py', '7cb1b6f0e3685a36ce61ca788c1101ccd6f3cc69c568c0731dc9955f2f5bdd83'),
})

# Additive V53: receiving; all V52 and earlier selectors stay frozen.
R5_DG18_RECEIVING_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_RECEIVING_SOURCE_20261210_V53'
R5_DG18_RECEIVING_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-receiving-python312.json'
R5_DG18_RECEIVING_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-receiving-execution-profile.json'
R5_DG18_RECEIVING_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_RECEIVING_BASE_SELECTION))
R5_DG18_RECEIVING_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_RECEIVING_BASE_SELECTION: 'f25109e032acc60c9e9de2e9ac085c3f108e37451caad1ab573f2905fb06eeae',
    R5_DG18_RECEIVING_EXECUTION_SELECTION: '9835084d1256ceab0e93db929e0b3234e35e9188f90525681aa59d2689462d90',
    COMPILER: 'c280188150b4550c29dcce593fc45e54d7c1525c6eafe685b5b27b9b5d95b7c2',
})
R5_DG18_RECEIVING_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-receiving-source-history/579b3e6a/skills/implementaudit/scripts/compile-work-graph.py', '418f958aaeef3f6390d20f557523288197cb54f1bf7c84489acfe701e5e29015'),
})

# Additive V54: lifecycle; all V53 and earlier selectors stay frozen.
R5_DG18_LIFECYCLE_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_LIFECYCLE_SOURCE_20261211_V54'
R5_DG18_LIFECYCLE_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-lifecycle-python312.json'
R5_DG18_LIFECYCLE_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-lifecycle-execution-profile.json'
R5_DG18_LIFECYCLE_ORIGINS = types.MappingProxyType(dict(R5_DG18_NATIVE_COMPATIBILITY_ORIGINS,
    base_actual_member=R5_DG18_LIFECYCLE_BASE_SELECTION))
R5_DG18_LIFECYCLE_PINS = types.MappingProxyType({
    **{name: pin for name, pin in R5_DG18_MANAGED_NAMED_PINS.items()
       if name not in (R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,
                       R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION)},
    R5_DG18_LIFECYCLE_BASE_SELECTION: '0dd84bf94140d333b1e3e95d5a29aac93b55f83a1ea6fb9a0c69698c62f87eae',
    R5_DG18_LIFECYCLE_EXECUTION_SELECTION: '59a96550798a1920324a5e0b183a14cec723661820fe50372993f0ccf4e20cc4',
    COMPILER: '4f355ec261ade6da1e0533310b784d2a4b8c5e8819f71282672d2c8ae72c7826',
})
R5_DG18_LIFECYCLE_PRIOR_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({
    COMPILER: ('test-support/r5-dg18-lifecycle-source-history/8551d08b/skills/implementaudit/scripts/compile-work-graph.py', 'c280188150b4550c29dcce593fc45e54d7c1525c6eafe685b5b27b9b5d95b7c2'),
})

# POSIX population-read closure changes only current compiler identity; V43 and predecessors remain frozen.
R5_COMMISSION03_POSIX_POPULATION_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_COMMISSION03_POSIX_POPULATION_SOURCE_20261209_V44'
R5_COMMISSION03_POSIX_POPULATION_PINS = types.MappingProxyType({
    **R5_COMMISSION03_CLOSURE_PINS,
    COMPILER: '4320e7bc58621bd88f484c4fefac2861d32f03d4a1f7943e4f5f7377775f63b7',
})
R5_PRE_POSIX_POPULATION_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({'skills/implementaudit/scripts/compile-work-graph.py': ('test-support/r5-commission03-posix-population-history/maine412/skills/implementaudit/scripts/compile-work-graph.py', '1295f98bc6989e80061f5d2451f094b43d761828d9d47f20c1942af3f7e0c5a8')})


# Event-wait closure changes only current compiler identity; V44 and predecessors remain frozen.
R5_COMMISSION03_EVENT_WAIT_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_COMMISSION03_EVENT_WAIT_SOURCE_20261209_V45'
R5_COMMISSION03_EVENT_WAIT_PINS = types.MappingProxyType({
    **R5_COMMISSION03_POSIX_POPULATION_PINS,
    COMPILER: '07540e7cb8123dee94ca6a0a03322648f093aedab9ca565f2d07df298ef4d331',
})
R5_PRE_EVENT_WAIT_COMPILER_PHYSICAL_HISTORY = types.MappingProxyType({'skills/implementaudit/scripts/compile-work-graph.py': ('test-support/r5-commission03-event-wait-history/candidatecfd7/skills/implementaudit/scripts/compile-work-graph.py', '4320e7bc58621bd88f484c4fefac2861d32f03d4a1f7943e4f5f7377775f63b7')})

R5_DG21_COMPOSED_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG21_COMPOSED_V55'
# Runtime 0.4.1 changed the scan registry; tuples pinning its predecessor keep those exact bytes.
R5_V041_PREDECESSOR_PHYSICAL_HISTORY = types.MappingProxyType({R5_SCAN_REGISTRY: (
    'test-support/v041-predecessor/scripts/verify-package.sh',
    'ea132140d64d2714f5a54356c4b79cd05dd2b32017c38cd2307115adc7ec6978')})
R5_DG21_COMPOSED_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg21-composed-python312.json'
R5_DG21_COMPOSED_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg21-composed-execution-profile.json'
R5_DG21_COMPOSED_ORIGINS = types.MappingProxyType(dict(R5_DG18_LIFECYCLE_ORIGINS,
    base_actual_member=R5_DG21_COMPOSED_BASE_SELECTION))
R5_DG21_COMPOSED_PINS = types.MappingProxyType({**{name: pin for name, pin in R5_DG18_LIFECYCLE_PINS.items()
    if name not in (R5_DG18_LIFECYCLE_BASE_SELECTION, R5_DG18_LIFECYCLE_EXECUTION_SELECTION)}, R5_DG21_COMPOSED_EXECUTION_SELECTION: '97d794d3325b1161b5e7c76f2ea48f25c88953a3d970d34e8101e62cbc442270', R5_DG21_COMPOSED_BASE_SELECTION: '5c0c336d54a9900fe72a3baf1fd4a847cf0ca26250ff0d171f66b4fe4fd2b903', COMPILER: '6d6f50b690fddb06bf555cbe49de81081481e02dc8635c7ecca2e3f8781050c2', R5_SCAN_REGISTRY: '6b21a7a45e058eb4122b203d7b394a313aa9d50177d3333f2e16ef6457d97add'})

# V56 selects the package builder and compiler for the corrected receipt reader.
# V55 keeps the original budget-7 program identity and its exact tuple.
R5_DG18_BUDGET8_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_BUDGET8_V56'
R5_DG18_BUDGET8_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-budget8-python312.json'
R5_DG18_BUDGET8_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-budget8-execution-profile.json'
R5_DG18_BUDGET8_ORIGINS = types.MappingProxyType(dict(R5_DG21_COMPOSED_ORIGINS,
    base_actual_member=R5_DG18_BUDGET8_BASE_SELECTION))
R5_DG18_BUDGET8_PINS = types.MappingProxyType({
    # Pin this independently of the predecessor after the inherited map.
    **{k: v for k, v in R5_DG21_COMPOSED_PINS.items()
       if k not in (R5_DG21_COMPOSED_BASE_SELECTION, R5_DG21_COMPOSED_EXECUTION_SELECTION)},
    COMPILER: '20b11b468aa0de7a1b1034c70063993ea4eb02f5f5ccc4538a3571c4d2173c0c',
    R5_DG18_BUDGET8_BASE_SELECTION: '978c9adf6c4018ada2bd72181c5e0441ef359356e0730720a901d6a6cff37d7e',
    R5_DG18_BUDGET8_EXECUTION_SELECTION: 'b4c8270ea3d3b8a585f6975764479d882e69ad77ddc9bf307549b3085fe0874a',
})

# V57 changes the compiler for current receipt and disposition inputs.
R5_DG18_DISCOVERY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_DISCOVERY_V57'
R5_DG18_DISCOVERY_PINS = types.MappingProxyType({
    **R5_DG18_BUDGET8_PINS,
    COMPILER: '26154ad4f6d795fe7d39308706b99c211bcd0b4f100b97c272022c7be456f857',
})


# V58 preserves V57 and binds the positive marker grammar.
R5_DG18_PROJECTION_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_PROJECTION_V58'
R5_DG18_PROJECTION_PINS = types.MappingProxyType({
    **R5_DG18_DISCOVERY_PINS,
    COMPILER: 'e2913d6500b37fde7875097b9443eefb2cb840d80f49aef334a366e04f5c6dfc',
})


# V59 preserves V58 and binds exclusive handoff packet selection.
R5_DG18_EXCLUSIVE_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_EXCLUSIVE_V59'
R5_DG18_EXCLUSIVE_PINS = types.MappingProxyType({
    **R5_DG18_PROJECTION_PINS,
    COMPILER: 'a29e0c789da24c0d44a766c239c9e524f965773c45b09abb830d0bc317f2ff25',
})


# V60 preserves V59 and binds C03 fence allocation, terminal order, and command boundary fixes.
R5_DG18_FENCE_BOUNDARY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_FENCE_BOUNDARY_V60'
R5_DG18_FENCE_BOUNDARY_PINS = types.MappingProxyType({
    **R5_DG18_EXCLUSIVE_PINS,
    COMPILER: '79fae033ce8ba96be13bb7f88c06c44c63292897641d9ccde36d88dac0b41231',
})


# V61 preserves V60 while qualifying shared capture syntax and bank ownership.
R5_DG18_CAPTURE_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_CAPTURE_V61'
R5_DG18_CAPTURE_PINS = types.MappingProxyType({
    **R5_DG18_FENCE_BOUNDARY_PINS,
    COMPILER: '951dca58d900f8139056df16813868ca2e00147d85d8c72f8d306228ff985d25',
})


# V62 preserves V61 while qualifying exact stream joins and capture names.
R5_DG18_STREAM_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_STREAM_V62'
R5_DG18_STREAM_PINS = types.MappingProxyType({
    **R5_DG18_CAPTURE_PINS,
    COMPILER: 'd86b0d38500aab80b05d794500122d17ed6e15ad22a0cb3062497be19aee5a72',
})


# V63 preserves V62 while qualifying typed declarations and DONE correspondence.
R5_DG18_DECLARATION_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_DECLARATION_V63'
R5_DG18_DECLARATION_PINS = types.MappingProxyType({
    **R5_DG18_STREAM_PINS,
    COMPILER: '5c3933ec796875e60661981a7c813b16f43f9c247925d062734a1d2daa04c039',
})


# V64 preserves V63 while qualifying comment boundary diagnostics.
R5_DG18_COMMENT_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_COMMENT_V64'
R5_DG18_COMMENT_PINS = types.MappingProxyType({
    **R5_DG18_DECLARATION_PINS,
    COMPILER: 'cc0970452e0b0151e593526ff96e53b254bbd0406eefd770e6184929f62c16b1',
})


# V65 preserves V64 while qualifying comment expansion extent.
R5_DG18_EXTENT_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_EXTENT_V65'
R5_DG18_EXTENT_PINS = types.MappingProxyType({
    **R5_DG18_COMMENT_PINS,
    COMPILER: '4cf18098fe8a06152114d9d7fb4b5db8f71eaa75833660777bc7884b61acfd44',
})


# V66 preserves V65 while qualifying stage ownership and descriptor routing.
R5_DG18_INVOCATION_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_INVOCATION_V66'
R5_DG18_INVOCATION_PINS = types.MappingProxyType({
    **R5_DG18_EXTENT_PINS,
    COMPILER: 'e704f8e405ce9ee468cb3e2367ead2fc0f462676b0b55ce8f4617587860a89ef',
})


# V67 preserves V66 while qualifying retained invocation effects and operand ownership.
R5_DG18_WRITERS_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_WRITERS_V67'
R5_DG18_WRITERS_PINS = types.MappingProxyType({
    **R5_DG18_INVOCATION_PINS,
    COMPILER: '9ffc3ab649174397aec05fa069d6108175af257eb1303f8f65c557ca9b169518',
})


# V68 preserves V67 while qualifying field extent, status, display and recorder ownership.
R5_DG18_OWNERSHIP_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_OWNERSHIP_V68'
R5_DG18_OWNERSHIP_PINS = types.MappingProxyType({
    **R5_DG18_WRITERS_PINS,
    COMPILER: '9e7f59a77b1449534c3ed98bc032017bd8464357d253e321310b52872a4ed294',
})


# V69 preserves V68 while qualifying positive display modes, decided field extent and wrapper operands.
R5_DG18_DOMAIN_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_DOMAIN_V69'
R5_DG18_DOMAIN_PINS = types.MappingProxyType({
    **R5_DG18_OWNERSHIP_PINS,
    COMPILER: '9947a15c59b906f16e6b764b99f82450cce0e6b500fc73c051911201b6f79e02',
})


# V70 preserves V69 while qualifying fully read display stages, one capture owner and lower-case status names.
R5_DG18_READING_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_READING_V70'
R5_DG18_READING_PINS = types.MappingProxyType({
    **R5_DG18_DOMAIN_PINS,
    COMPILER: '175df22a7c1a321990c6d14c2304f95dc313de6881dab0252bc2fc760b2cb0a8',
})


# V71 preserves V70 while enforcing wrapper/option validation, whole-tail quote parity and phase-alias containment.
R5_DG18_WRAPPER_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_WRAPPER_V71'
R5_DG18_WRAPPER_PINS = types.MappingProxyType({
    **R5_DG18_READING_PINS,
    COMPILER: 'f604fd4ece54d3a170113d7273cf08abf28c3269c9a3b7c60f8422ce8f21a61d',
})


# V72 preserves V71 while closing phase realpath/dotdot/broken-symlink aliases and uncontracted prior-stage apostrophe splits.
R5_DG18_ALIAS_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_ALIAS_V72'
R5_DG18_ALIAS_PINS = types.MappingProxyType({
    **R5_DG18_WRAPPER_PINS,
    COMPILER: 'f4a10bde994bdb997521d75b2acbc09ac64f8b3c4233f13899e0a78e177a9809',
})


# V73 preserves V72 while closing apostrophe-split producer/goal bypasses, case-insensitive Capture:, and broken subdir/junction aliases.
R5_DG18_APOSTROPHE_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_APOSTROPHE_V73'
R5_DG18_APOSTROPHE_PINS = types.MappingProxyType({
    **R5_DG18_ALIAS_PINS,
    COMPILER: '534a00c54708d2a6d130eb4ac181f19a5b844c800dd9eb0da3f8b82785cd41cd',
})


# V74 preserves V73 while closing double-quoted scalar variable producers in apostrophe-split guard and ROADMAP broken-symlink precedence.
R5_DG18_SCALAR_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_SCALAR_V74'
R5_DG18_SCALAR_PINS = types.MappingProxyType({
    **R5_DG18_APOSTROPHE_PINS,
    COMPILER: '96c2ff41861a50173def3942eaeb9d0201f9e19ac521bc56a47e57007773ec26',
})


# V75 preserves V74 and carries the bounded corrections that followed the examination of 2999bf9f.
R5_DG18_BATTERY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_BATTERY_V75'
R5_DG18_BATTERY_PINS = types.MappingProxyType({
    **R5_DG18_SCALAR_PINS,
    COMPILER: '01f8b6bb1fdf2b46674208d2c41a51df419aa4b2499ebf01211deb6bf97de815',
})


# V78 preserves V75 and carries the phase custody correction after a33d080c.
R5_DG18_CUSTODY_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_CUSTODY_V78'
R5_DG18_CUSTODY_PINS = types.MappingProxyType({
    **R5_DG18_BATTERY_PINS,
    COMPILER: '480dbd7347d69f0557e79d2d338b09c4a4cb71ab5898075ec33424925ebdcf2e',
})


# V79 preserves V78 and carries the phase discovery correction after 9580d3bf.
R5_DG18_DISCOVERY79_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_DISCOVERY79_V79'
R5_DG18_DISCOVERY79_PINS = types.MappingProxyType({
    **R5_DG18_CUSTODY_PINS,
    COMPILER: 'bc44768baa84a70f26290453cfc804eac4c5ad219060eb328ead457b9124d5bf',
})


# V80 preserves V79 and carries the retained identity correction after b417c92a.
R5_DG18_SNAPSHOT80_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_SNAPSHOT80_V80'
R5_DG18_SNAPSHOT80_PINS = types.MappingProxyType({
    **R5_DG18_DISCOVERY79_PINS,
    COMPILER: '1b063297e298094fcea26971462aa903234e0b3661eada535563d11e57380e49',
})


# V81 preserves V80 and carries the physical member correction after bb6c7d48.
R5_DG18_MEMBER81_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_MEMBER81_V81'
R5_DG18_MEMBER81_PINS = types.MappingProxyType({
    **R5_DG18_SNAPSHOT80_PINS,
    COMPILER: '3d78f9f2310c87ab53a28661849324e640e7aac0b416bfbaee8194af92563c14',
})


# V82 preserves V81 and carries the live phase correction after d17dff30.
R5_DG18_LIVE82_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_LIVE82_V82'
R5_DG18_LIVE82_PINS = types.MappingProxyType({
    **R5_DG18_MEMBER81_PINS,
    COMPILER: 'd10aa6b3c9b0adcba61a37e933f9dbb0f282b15ada2defdcd2b4eaae947a706e',
})


# V83 preserves V82 and carries the selector scope correction after 113847b5.
R5_DG18_SCOPE83_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_SCOPE83_V83'
R5_DG18_SCOPE83_PINS = types.MappingProxyType({
    **R5_DG18_LIVE82_PINS,
    COMPILER: '6df6238326b26e8d3ce8481fcb8465bba9024fdbe45708babeba01a00357b082',
})


# V84 preserves V83 and carries the phase record correction after 0596476f.
R5_DG18_RECORD84_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_RECORD84_V84'
R5_DG18_RECORD84_PINS = types.MappingProxyType({
    **R5_DG18_SCOPE83_PINS,
    COMPILER: '77360b31a89c0065434761ea514df8c66ce84c87f701c828bf17bbfc3c096979',
})


# V85 preserves V84 and carries the Andon layout correction after 5a760db6.
R5_DG18_LAYOUT85_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_LAYOUT85_V85'
R5_DG18_LAYOUT85_PINS = types.MappingProxyType({
    **R5_DG18_RECORD84_PINS,
    COMPILER: '66e1c04f00392075f3ebcf88fe36ed7be3d627226460cee4b62efb0c2ea572bb',
})


# V86 preserves V85 and carries the live line correction after fc46cafc.
R5_DG18_LINE86_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_LINE86_V86'
R5_DG18_LINE86_PINS = types.MappingProxyType({
    **R5_DG18_LAYOUT85_PINS,
    COMPILER: 'ae5c00edc1baba90cfc423ccfa30649395d472eab89d92df1a2937e29759d022',
})


# V87 preserves V86 and carries the record binding correction after 65cb432b.
R5_DG18_BIND87_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_BIND87_V87'
R5_DG18_BIND87_PINS = types.MappingProxyType({
    **R5_DG18_LINE86_PINS,
    COMPILER: '47c2065cd1145911a837a4d7841a9ffd64bfd8b9dd722111d4bf9bce9bb8b83c',
})


# V88 preserves V87 and carries the record owner correction after c9b60ebd.
R5_DG18_OWNER88_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_OWNER88_V88'
R5_DG18_OWNER88_PINS = types.MappingProxyType({
    **R5_DG18_BIND87_PINS,
    COMPILER: '40e7e779f4bbdf2085d6c53fb2542fe65170e45374f12acb680d9e77f3a00d1c',
})


# V89 preserves V88 and carries the lesson proof correction after fde341c6.
R5_DG18_PROOF89_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_PROOF89_V89'
R5_DG18_PROOF89_PINS = types.MappingProxyType({
    **R5_DG18_OWNER88_PINS,
    COMPILER: '1578f91f7871fcc6d7e02ea0002d1e5c5dcc2edaee29f856da6cf5b36d463960',
})


# V90 preserves V89 and carries the chain scope correction after 8a903a8b.
R5_DG18_CHAIN90_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_CHAIN90_V90'
R5_DG18_CHAIN90_PINS = types.MappingProxyType({
    **R5_DG18_PROOF89_PINS,
    COMPILER: '5d1616b1c7cc92a0d4ec7d5e8f3c879ba18137c0b132c6e2740991b1c598312d',
})


# V91 preserves V90 and carries the record domain correction after a822c944.
R5_DG18_DOMAIN91_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_DOMAIN91_V91'
R5_DG18_DOMAIN91_PINS = types.MappingProxyType({
    **R5_DG18_CHAIN90_PINS,
    COMPILER: 'caf8c86721a00b93247ce14e7f064eb1876ee3575e3a71264e04a7e3b0e64a67',
})


# V92 preserves V91 and carries the record input correction after 4201a69f.
R5_DG18_INPUT92_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_INPUT92_V92'
R5_DG18_INPUT92_PINS = types.MappingProxyType({
    **R5_DG18_DOMAIN91_PINS,
    COMPILER: '7397a41be28ab9929290a0aa76cbea0bd5ef9c448233d228fd1f4c48dc248aa8',
})


# V93 preserves V92 and carries the record identity correction after 30692f64.
R5_DG18_NARROW93_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_NARROW93_V93'
R5_DG18_NARROW93_PINS = types.MappingProxyType({
    **R5_DG18_INPUT92_PINS,
    COMPILER: '01504daf58da78d84731787798903c0676beb3750ce71d6b854fa4cf8e40982d',
})


# V94 preserves V93 and carries the record grammar correction after be1b6e59.
R5_DG18_GRAMMAR94_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_GRAMMAR94_V94'
R5_DG18_GRAMMAR94_PINS = types.MappingProxyType({
    **R5_DG18_NARROW93_PINS,
    COMPILER: '1fb9c2e0b1c203912c69a1c5f4f4104b264c3bd7707d946f9313feb3da31c456',
})


# V95 preserves V94 and carries the record receiving correction after 614be0eb.
R5_DG18_RECEIVING95_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_RECEIVING95_V95'
R5_DG18_RECEIVING95_PINS = types.MappingProxyType({
    **R5_DG18_GRAMMAR94_PINS,
    COMPILER: '2488d12c294f44065b976e8b367ce9ad0255ea9a1bd3a501d2b6772d0b67a901',
})


R5_DG18_BUDGET11_BASE_SELECTION = 'fixtures/work-graph-c5-inputs/execution-r5-hosted-ubuntu24-dg18-budget11-python312.json'
R5_DG18_BUDGET11_EXECUTION_SELECTION = 'fixtures/work-graph-c5-inputs/genuine-r5-hosted-ubuntu24-dg18-budget11-execution-profile.json'
R5_DG18_BUDGET11_ORIGINS = types.MappingProxyType(dict(R5_DG18_BUDGET8_ORIGINS,
    base_actual_member=R5_DG18_BUDGET11_BASE_SELECTION))

# V96 preserves V95 and carries the record structure correction after 060eeb1f.
R5_DG18_STRUCTURE96_SOURCE_REVISION = 'R5_HOSTED_UBUNTU24_DG18_STRUCTURE96_V96'
R5_DG18_STRUCTURE96_PINS = types.MappingProxyType({
    **{k: v for k, v in R5_DG18_RECEIVING95_PINS.items()
       if k not in (R5_DG18_BUDGET8_BASE_SELECTION, R5_DG18_BUDGET8_EXECUTION_SELECTION)},
    R5_DG18_BUDGET11_BASE_SELECTION: '30a8cfb9aacb3382e1a306544a78a2f7dc27d3070e33f8754ebb2647626525e8',
    R5_DG18_BUDGET11_EXECUTION_SELECTION: '340ae83516126d1610beb6c17615bdffdd6e2b4cf98a057913fec744de913012',
    COMPILER: '03724be700a8bf1ea5c64b4a42191978a62f5c5c6940afcab18995aaed7974e7',
})


def _selection(profile,source_revision=None):
    if source_revision == R5_DG18_STRUCTURE96_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record structure requires the fixed R5 hosted source profile')
        return (R5_DG18_STRUCTURE96_PINS, R5_DG18_BUDGET11_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET11_EXECUTION_SELECTION, R5_DG18_BUDGET11_ORIGINS)
    if source_revision == R5_DG18_RECEIVING95_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record receiving requires the fixed R5 hosted source profile')
        return (R5_DG18_RECEIVING95_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_GRAMMAR94_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record grammar requires the fixed R5 hosted source profile')
        return (R5_DG18_GRAMMAR94_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_NARROW93_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record identity requires the fixed R5 hosted source profile')
        return (R5_DG18_NARROW93_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_INPUT92_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record input requires the fixed R5 hosted source profile')
        return (R5_DG18_INPUT92_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_DOMAIN91_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record domain requires the fixed R5 hosted source profile')
        return (R5_DG18_DOMAIN91_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_CHAIN90_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 chain scope requires the fixed R5 hosted source profile')
        return (R5_DG18_CHAIN90_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_PROOF89_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 lesson proof requires the fixed R5 hosted source profile')
        return (R5_DG18_PROOF89_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_OWNER88_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record owner requires the fixed R5 hosted source profile')
        return (R5_DG18_OWNER88_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_BIND87_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 record binding requires the fixed R5 hosted source profile')
        return (R5_DG18_BIND87_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_LINE86_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 live line requires the fixed R5 hosted source profile')
        return (R5_DG18_LINE86_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_LAYOUT85_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 Andon layout requires the fixed R5 hosted source profile')
        return (R5_DG18_LAYOUT85_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_RECORD84_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 phase record requires the fixed R5 hosted source profile')
        return (R5_DG18_RECORD84_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_SCOPE83_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 selector scope requires the fixed R5 hosted source profile')
        return (R5_DG18_SCOPE83_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_LIVE82_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 live phase requires the fixed R5 hosted source profile')
        return (R5_DG18_LIVE82_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_MEMBER81_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 physical member requires the fixed R5 hosted source profile')
        return (R5_DG18_MEMBER81_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_SNAPSHOT80_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 retained identity requires the fixed R5 hosted source profile')
        return (R5_DG18_SNAPSHOT80_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_DISCOVERY79_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 phase discovery requires the fixed R5 hosted source profile')
        return (R5_DG18_DISCOVERY79_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_CUSTODY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 custody requires the fixed R5 hosted source profile')
        return (R5_DG18_CUSTODY_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_BATTERY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_BATTERY_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_SCALAR_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_SCALAR_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_APOSTROPHE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_APOSTROPHE_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_ALIAS_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_ALIAS_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_WRAPPER_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_WRAPPER_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_READING_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_READING_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_DOMAIN_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_DOMAIN_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_OWNERSHIP_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ownership requires the fixed R5 hosted source profile')
        return (R5_DG18_OWNERSHIP_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_WRITERS_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 writers requires the fixed R5 hosted source profile')
        return (R5_DG18_WRITERS_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_INVOCATION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 invocation requires the fixed R5 hosted source profile')
        return (R5_DG18_INVOCATION_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_EXTENT_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 extent requires the fixed R5 hosted source profile')
        return (R5_DG18_EXTENT_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_COMMENT_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 comment requires the fixed R5 hosted source profile')
        return (R5_DG18_COMMENT_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_DECLARATION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 declaration requires the fixed R5 hosted source profile')
        return (R5_DG18_DECLARATION_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_STREAM_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 stream requires the fixed R5 hosted source profile')
        return (R5_DG18_STREAM_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_CAPTURE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 capture requires the fixed R5 hosted source profile')
        return (R5_DG18_CAPTURE_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_FENCE_BOUNDARY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 fence-boundary selection requires the fixed R5 hosted source profile')
        return (R5_DG18_FENCE_BOUNDARY_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_EXCLUSIVE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 exclusive selection requires the fixed R5 hosted source profile')
        return (R5_DG18_EXCLUSIVE_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_PROJECTION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 projection requires the fixed R5 hosted source profile')
        return (R5_DG18_PROJECTION_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_DISCOVERY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 discovery requires the fixed R5 hosted source profile')
        return (R5_DG18_DISCOVERY_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG18_BUDGET8_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 budget 8 requires the fixed R5 hosted source profile')
        return (R5_DG18_BUDGET8_PINS, R5_DG18_BUDGET8_BASE_SELECTION, R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,
                R5_DG18_BUDGET8_EXECUTION_SELECTION, R5_DG18_BUDGET8_ORIGINS)
    if source_revision == R5_DG21_COMPOSED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG21 composed source requires the fixed R5 hosted source profile')
        return R5_DG21_COMPOSED_PINS,R5_DG21_COMPOSED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG21_COMPOSED_EXECUTION_SELECTION,R5_DG21_COMPOSED_ORIGINS
    if source_revision == R5_COMMISSION03_EVENT_WAIT_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Commission03 event-wait source requires the fixed R5 hosted source profile')
        return R5_COMMISSION03_EVENT_WAIT_PINS,R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION,R5_R0010_RELEASE_IDENTITY_ORIGINS
    if source_revision == R5_COMMISSION03_POSIX_POPULATION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Commission03 POSIX population source requires the fixed R5 hosted source profile')
        return R5_COMMISSION03_POSIX_POPULATION_PINS,R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION,R5_R0010_RELEASE_IDENTITY_ORIGINS
    if source_revision == R5_DG18_LIFECYCLE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 lifecycle source requires the fixed R5 hosted source profile')
        return R5_DG18_LIFECYCLE_PINS,R5_DG18_LIFECYCLE_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_LIFECYCLE_EXECUTION_SELECTION,R5_DG18_LIFECYCLE_ORIGINS
    if source_revision == R5_DG18_RECEIVING_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 receiving source requires the fixed R5 hosted source profile')
        return R5_DG18_RECEIVING_PINS,R5_DG18_RECEIVING_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_RECEIVING_EXECUTION_SELECTION,R5_DG18_RECEIVING_ORIGINS
    if source_revision == R5_DG18_SERIAL_ARCHIVE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 serial archive source requires the fixed R5 hosted source profile')
        return R5_DG18_SERIAL_ARCHIVE_PINS,R5_DG18_SERIAL_ARCHIVE_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_SERIAL_ARCHIVE_EXECUTION_SELECTION,R5_DG18_SERIAL_ARCHIVE_ORIGINS
    if source_revision == R5_DG18_SELECTED_ACTION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 selected action source requires the fixed R5 hosted source profile')
        return R5_DG18_SELECTED_ACTION_PINS,R5_DG18_SELECTED_ACTION_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_SELECTED_ACTION_EXECUTION_SELECTION,R5_DG18_SELECTED_ACTION_ORIGINS
    if source_revision == R5_DG18_TYPED_CONTINUITY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 typed continuity source requires the fixed R5 hosted source profile')
        return R5_DG18_TYPED_CONTINUITY_PINS,R5_DG18_TYPED_CONTINUITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_TYPED_CONTINUITY_EXECUTION_SELECTION,R5_DG18_TYPED_CONTINUITY_ORIGINS
    if source_revision == R5_DG18_ORDINARY_PROGRESS_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 ordinary progress source requires the fixed R5 hosted source profile')
        return R5_DG18_ORDINARY_PROGRESS_PINS,R5_DG18_ORDINARY_PROGRESS_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_ORDINARY_PROGRESS_EXECUTION_SELECTION,R5_DG18_ORDINARY_PROGRESS_ORIGINS
    if source_revision == R5_DG18_FINAL_ADMISSION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 final admission source requires the fixed R5 hosted source profile')
        return R5_DG18_FINAL_ADMISSION_PINS,R5_DG18_FINAL_ADMISSION_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_FINAL_ADMISSION_EXECUTION_SELECTION,R5_DG18_FINAL_ADMISSION_ORIGINS
    if source_revision == R5_DG18_REALHOST_0175_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 real-host 0.175 source requires the fixed R5 hosted source profile')
        return R5_DG18_REALHOST_0175_PINS,R5_DG18_REALHOST_0175_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_REALHOST_0175_EXECUTION_SELECTION,R5_DG18_REALHOST_0175_ORIGINS
    if source_revision == R5_DG18_MANAGED_NAMED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 managed named source requires the fixed R5 hosted source profile')
        return R5_DG18_MANAGED_NAMED_PINS,R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION,R5_DG18_NATIVE_COMPATIBILITY_ORIGINS
    if source_revision == R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 native compatibility source requires the fixed R5 hosted source profile')
        return R5_DG18_NATIVE_COMPATIBILITY_PINS,R5_DG18_NATIVE_COMPATIBILITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_NATIVE_COMPATIBILITY_EXECUTION_SELECTION,R5_DG18_NATIVE_COMPATIBILITY_ORIGINS
    if source_revision == R5_DG18_COMPLEMENTARY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 successor source requires the fixed R5 hosted source profile')
        return R5_DG18_COMPLEMENTARY_PINS,R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION,R5_R0010_RELEASE_IDENTITY_ORIGINS
    if source_revision == R5_COMMISSION03_CLOSURE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Commission03 closure source requires the fixed R5 hosted source profile')
        return R5_COMMISSION03_CLOSURE_PINS,R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION,R5_R0010_RELEASE_IDENTITY_ORIGINS
    if source_revision == R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('R0010 release identity source requires the fixed R5 hosted source profile')
        return R5_R0010_RELEASE_IDENTITY_PINS,R5_R0010_RELEASE_IDENTITY_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_R0010_RELEASE_IDENTITY_EXECUTION_SELECTION,R5_R0010_RELEASE_IDENTITY_ORIGINS
    if source_revision == R5_DG18_R0007_COMBINED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 R0007 combined source requires the fixed R5 hosted source profile')
        return R5_DG18_R0007_COMBINED_PINS,R5_DG18_FINAL_COMPOSED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_FINAL_COMPOSED_EXECUTION_SELECTION,R5_DG18_FINAL_COMPOSED_ORIGINS
    if source_revision == R5_R0007_RECURRENCE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('R0007 recurrence source requires the fixed R5 hosted source profile')
        return R5_R0007_RECURRENCE_PINS,R5_TRIFECTA_METADATA_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_TRIFECTA_METADATA_EXECUTION_SELECTION,R5_TRIFECTA_METADATA_ORIGINS
    if source_revision == R5_DG18_CLAIM_SCOPE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 claim scope source requires the fixed R5 hosted source profile')
        return R5_DG18_CLAIM_SCOPE_PINS,R5_DG18_FINAL_COMPOSED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_FINAL_COMPOSED_EXECUTION_SELECTION,R5_DG18_FINAL_COMPOSED_ORIGINS
    if source_revision == R5_DG18_FINAL_COMPOSED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 final composed source requires the fixed R5 hosted source profile')
        return R5_DG18_FINAL_COMPOSED_PINS,R5_DG18_FINAL_COMPOSED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_FINAL_COMPOSED_EXECUTION_SELECTION,R5_DG18_FINAL_COMPOSED_ORIGINS
    if source_revision == R5_DG18_OPEN_VERIFIED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 OPEN_VERIFIED source requires the fixed R5 hosted source profile')
        return R5_DG18_OPEN_VERIFIED_PINS,R5_DG18_OPEN_VERIFIED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_OPEN_VERIFIED_EXECUTION_SELECTION,R5_DG18_OPEN_VERIFIED_ORIGINS
    if source_revision == R5_DG18_COMPILER_BOUND_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 compiler-bound source requires the fixed R5 hosted source profile')
        return R5_DG18_COMPILER_BOUND_PINS,R5_DG18_NAMED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_NAMED_EXECUTION_SELECTION,R5_DG18_NAMED_ORIGINS
    if source_revision == R5_DG18_NAMED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 named source requires the fixed R5 hosted source profile')
        return R5_DG18_NAMED_PINS,R5_DG18_NAMED_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_NAMED_EXECUTION_SELECTION,R5_DG18_NAMED_ORIGINS
    if source_revision == R5_DG18_PRINCIPAL_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 principal source requires the fixed R5 hosted source profile')
        return R5_DG18_PRINCIPAL_PINS,R5_DG18_PRINCIPAL_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_DG18_PRINCIPAL_EXECUTION_SELECTION,R5_DG18_PRINCIPAL_ORIGINS
    if source_revision == R5_DG18_WINDOW_CLOCK_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('DG18 window-clock source requires the fixed R5 hosted source profile')
        return R5_DG18_WINDOW_CLOCK_PINS,R5_ROUTE_REF_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_ROUTE_REF_EXECUTION_SELECTION,R5_ROUTE_REF_ORIGINS
    if source_revision == R5_TRIFECTA_METADATA_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Trifecta metadata source requires the fixed R5 hosted source profile')
        return R5_TRIFECTA_METADATA_PINS,R5_TRIFECTA_METADATA_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_TRIFECTA_METADATA_EXECUTION_SELECTION,R5_TRIFECTA_METADATA_ORIGINS
    if source_revision == R5_BWP_UNRESOLVED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('BWP unresolved source requires the fixed R5 hosted source profile')
        return R5_BWP_UNRESOLVED_PINS,R5_SSS_PACKAGE_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_SSS_PACKAGE_EXECUTION_SELECTION,R5_SSS_PACKAGE_ORIGINS
    if source_revision == R5_SSS_PACKAGE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('SSS package source requires the fixed R5 hosted source profile')
        return R5_SSS_PACKAGE_PINS,R5_SSS_PACKAGE_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_SSS_PACKAGE_EXECUTION_SELECTION,R5_SSS_PACKAGE_ORIGINS
    if source_revision == R5_ROUTE_REF_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Route reference requires the fixed R5 hosted source profile')
        return R5_ROUTE_REF_PINS,R5_ROUTE_REF_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_ROUTE_REF_EXECUTION_SELECTION,R5_ROUTE_REF_ORIGINS
    if source_revision == R5_BUDGET6_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Budget 6 requires the fixed R5 hosted source profile')
        return R5_BUDGET6_PINS,R5_BUDGET6_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_BUDGET6_EXECUTION_SELECTION,R5_BUDGET6_ORIGINS
    if source_revision == R5_F_CURRENT_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('F current source requires the fixed R5 hosted source profile')
        return R5_F_CURRENT_PINS,R5_IMAGE23_RUNTIME_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_IMAGE23_RUNTIME_EXECUTION_SELECTION,R5_IMAGE23_RUNTIME_ORIGINS
    if source_revision == R5_IMAGE23_ACL_NAMESPACE_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('image23 namespace ACL runtime source requires the fixed R5 hosted source profile')
        return R5_IMAGE23_ACL_NAMESPACE_RUNTIME_PINS,R5_IMAGE23_RUNTIME_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_IMAGE23_RUNTIME_EXECUTION_SELECTION,R5_IMAGE23_RUNTIME_ORIGINS
    if source_revision == R5_IMAGE23_CACHE02_ENTROPY_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('image23 cache02 entropy runtime source requires the fixed R5 hosted source profile')
        return R5_IMAGE23_CACHE02_ENTROPY_RUNTIME_PINS,R5_IMAGE23_CACHE02_RUNTIME_BASE_SELECTION,R5_IMAGE23_CACHE02_RUNTIME_PROVIDER_SELECTION,R5_IMAGE23_CACHE02_RUNTIME_EXECUTION_SELECTION,R5_IMAGE23_CACHE02_RUNTIME_ORIGINS
    if source_revision == R5_IMAGE23_ENTROPY_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('image23 entropy runtime source requires the fixed R5 hosted source profile')
        return R5_IMAGE23_ENTROPY_RUNTIME_PINS,R5_IMAGE23_RUNTIME_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_IMAGE23_RUNTIME_EXECUTION_SELECTION,R5_IMAGE23_RUNTIME_ORIGINS
    if source_revision == R5_IMAGE23_CACHE02_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('image23 cache02 runtime source requires the fixed R5 hosted source profile')
        return R5_IMAGE23_CACHE02_RUNTIME_PINS,R5_IMAGE23_CACHE02_RUNTIME_BASE_SELECTION,R5_IMAGE23_CACHE02_RUNTIME_PROVIDER_SELECTION,R5_IMAGE23_CACHE02_RUNTIME_EXECUTION_SELECTION,R5_IMAGE23_CACHE02_RUNTIME_ORIGINS
    if source_revision == R5_IMAGE23_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('image23 runtime source requires the fixed R5 hosted source profile')
        return R5_IMAGE23_RUNTIME_PINS,R5_IMAGE23_RUNTIME_BASE_SELECTION,R5_IMAGE23_RUNTIME_PROVIDER_SELECTION,R5_IMAGE23_RUNTIME_EXECUTION_SELECTION,R5_IMAGE23_RUNTIME_ORIGINS
    if source_revision == R5_HOST02_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('host02 runtime source requires the fixed R5 hosted source profile')
        return R5_HOST02_RUNTIME_PINS,R5_HOST02_RUNTIME_BASE_SELECTION,R5_HOST02_RUNTIME_PROVIDER_SELECTION,R5_HOST02_RUNTIME_EXECUTION_SELECTION,R5_HOST02_RUNTIME_ORIGINS
    if source_revision == R5_CANONICAL02_RUNTIME_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('canonical02 runtime source requires the fixed R5 hosted source profile')
        return R5_CANONICAL02_RUNTIME_PINS,R5_CANONICAL02_RUNTIME_BASE_SELECTION,R5_CANONICAL02_RUNTIME_PROVIDER_SELECTION,R5_CANONICAL02_RUNTIME_EXECUTION_SELECTION,R5_CANONICAL02_RUNTIME_ORIGINS
    if source_revision == R5_STAGE_B_COMPILER_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Stage-B compiler source requires the fixed R5 hosted source profile')
        return R5_STAGE_B_COMPILER_PINS,R5_STAGE_B_COMPILER_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_STAGE_B_COMPILER_EXECUTION_SELECTION,R5_STAGE_B_COMPILER_ORIGINS
    if source_revision == R5_SEALED_QUALIFIER_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('sealed qualifier source requires the fixed R5 hosted source profile')
        return R5_SEALED_QUALIFIER_PINS,R5_FINAL_SUCCESSOR_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_FINAL_SUCCESSOR_EXECUTION_SELECTION,R5_FINAL_SUCCESSOR_ORIGINS
    if source_revision == R5_5S_SUCCESSOR_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('5S successor source requires the fixed R5 hosted source profile')
        return R5_5S_SUCCESSOR_PINS,R5_FINAL_SUCCESSOR_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_FINAL_SUCCESSOR_EXECUTION_SELECTION,R5_FINAL_SUCCESSOR_ORIGINS
    if source_revision == R5_T14_SUCCESSOR_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('T14 successor source requires the fixed R5 hosted source profile')
        return R5_T14_SUCCESSOR_PINS,R5_FINAL_SUCCESSOR_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_FINAL_SUCCESSOR_EXECUTION_SELECTION,R5_FINAL_SUCCESSOR_ORIGINS
    if source_revision == R5_FINAL_SUCCESSOR_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('final shared-successor source requires the fixed R5 hosted source profile')
        return R5_FINAL_SUCCESSOR_PINS,R5_FINAL_SUCCESSOR_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_FINAL_SUCCESSOR_EXECUTION_SELECTION,R5_FINAL_SUCCESSOR_ORIGINS
    if source_revision == R5_SHARED_SUCCESSOR_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('shared-successor source requires the fixed R5 hosted source profile')
        return R5_SHARED_SUCCESSOR_PINS,R5_SCAN_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_SCAN_EXECUTION_SELECTION,R5_SCAN_ORIGINS
    if source_revision == R5_CURRENT_PHASE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Current-phase compiler successor requires the fixed R5 hosted source profile')
        return R5_CURRENT_PHASE_PINS,R5_SCAN_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_SCAN_EXECUTION_SELECTION,R5_SCAN_ORIGINS
    if source_revision == R5_N07_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('N07 compiler successor requires the fixed R5 hosted source profile')
        return R5_N07_PINS,R5_SCAN_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_SCAN_EXECUTION_SELECTION,R5_SCAN_ORIGINS
    if source_revision == R5_SCAN_REPAIRED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Verifier scan repair requires the fixed R5 hosted source profile')
        return R5_SCAN_REPAIRED_PINS,R5_SCAN_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_SCAN_EXECUTION_SELECTION,R5_SCAN_ORIGINS
    if source_revision == R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Current native owner source requires the fixed R5 hosted profile')
        return R5_NATIVE_OWNER_PROFILE_PINS,R5_BUDGET5_BUILDER_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_BUDGET5_BUILDER_EXECUTION_SELECTION,R5_BUDGET5_BUILDER_ORIGINS
    if source_revision == R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Current compiler source requires the fixed R5 hosted profile')
        return R5_DG17_OWNER_TEMPORARY_PINS,R5_BUDGET5_BUILDER_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_BUDGET5_BUILDER_EXECUTION_SELECTION,R5_BUDGET5_BUILDER_ORIGINS
    if source_revision == R5_BUDGET5_BUILDER_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Current builder source requires the fixed R5 hosted profile')
        return R5_BUDGET5_BUILDER_PINS,R5_BUDGET5_BUILDER_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_BUDGET5_BUILDER_EXECUTION_SELECTION,R5_BUDGET5_BUILDER_ORIGINS
    if source_revision == R5_DG17_COMPOSED_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Current composed source requires the fixed R5 hosted profile')
        return R5_DG17_COMPOSED_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_RUNTIME_DIRECTORY_MODE_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_RUNTIME_DIRECTORY_MODE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Runtime directory mode successor requires the fixed R5 hosted profile')
        return R5_RUNTIME_DIRECTORY_MODE_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_RUNTIME_DIRECTORY_MODE_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_RUNTIME_DEFAULT_ACL_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Runtime default ACL successor requires the fixed R5 hosted profile')
        return R5_RUNTIME_DEFAULT_ACL_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_RUNTIME_DEFAULT_ACL_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_RUNTIME_DIRECTORY_REASON_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Runtime directory reason successor requires the fixed R5 hosted profile')
        return R5_RUNTIME_DIRECTORY_REASON_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_TEMPLATE_POPULATION_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_TEMPLATE_POPULATION_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Template population successor requires the fixed R5 hosted profile')
        return R5_TEMPLATE_POPULATION_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_TEMPLATE_POPULATION_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_INNER_CAPTURE_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Unknown fixed R5 inner-capture source profile')
        return R5_INNER_CAPTURE_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_HOSTED_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_CONTINUITY_RECEIVER_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Unknown fixed R5 continuity-receiver source profile')
        return R5_CONTINUITY_RECEIVER_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_HOSTED_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_QUALIFIER_REPAIR_SOURCE_REVISION:
        if type(source_revision) is not str or type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Unknown fixed R5 qualifier-repair source profile')
        return R5_QUALIFIER_REPAIR_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_HOSTED_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_HOSTED_SOURCE_REVISION:
        if type(profile) is not str or profile != R5_HOSTED_PROFILE:
            raise ValueError('Unknown fixed R5 hosted C5 source profile')
        return R5_HOSTED_PINS,R5_HOSTED_BASE_SELECTION,R5_HOSTED_PROVIDER_SELECTION,R5_HOSTED_EXECUTION_SELECTION,R5_HOSTED_ORIGINS
    if source_revision == R5_WINDOWS_CAPTURE_SOURCE_REVISION:
        if type(profile) is not str or profile != R4_BUILD_CACHE_PROFILE:
            raise ValueError('Unknown fixed R5 Windows capture source profile')
        _,base,provider,execution,origins=_selection(profile,R4_BUILD_CACHE_SOURCE_REVISION)
        return R5_WINDOWS_CAPTURE_PINS,base,provider,execution,origins
    if source_revision == R5_WINDOWS_INITIALIZATION_SOURCE_REVISION:
        if type(profile) is not str or profile != R4_BUILD_CACHE_PROFILE:
            raise ValueError('Unknown fixed R5 Windows initialization source profile')
        _,base,provider,execution,origins=_selection(profile,R4_BUILD_CACHE_SOURCE_REVISION)
        return R5_WINDOWS_INITIALIZATION_PINS,base,provider,execution,origins
    if source_revision == R4_INITIALIZATION_SOURCE_REVISION:
        if type(profile) is not str or profile != R4_BUILD_CACHE_PROFILE:
            raise ValueError('Unknown fixed R4 initialization source profile')
        _,base,provider,execution,origins=_selection(profile,R4_BUILD_CACHE_SOURCE_REVISION)
        return R4_INITIALIZATION_PINS,base,provider,execution,origins
    if source_revision == R4_BUILD_CACHE_SOURCE_REVISION:
        if type(profile) is not str or profile != R4_BUILD_CACHE_PROFILE:
            raise ValueError('Unknown fixed R4 build-local compression C5 profile')
        return R4_BUILD_CACHE_PINS,R4_BUILD_CACHE_BASE_SELECTION,R4_PROVIDER_SELECTION,R4_BUILD_CACHE_EXECUTION_SELECTION,R4_BUILD_CACHE_ORIGINS
    if source_revision == R4_PREFIX_RESULT_SOURCE_REVISION:
        if type(profile) is not str or profile != R4_CORRESPONDENCE_PROFILE:
            raise ValueError('Unknown fixed R4 prefix-result C5 profile')
        return R4_PREFIX_RESULT_PINS,R4_BASE_SELECTION,R4_PROVIDER_SELECTION,R4_EXECUTION_SELECTION,R4_ORIGINS
    if source_revision == R4_COMPOSED_SOURCE_REVISION:
        if type(profile) is not str or profile not in R4_COMPOSED_PINS:
            raise ValueError('Unknown fixed R4 composed C5 profile')
        previous = R4_SOURCE_REVISION if profile == R4_CORRESPONDENCE_PROFILE else None
        _,base,provider,execution,origins=_selection(profile,previous)
        return R4_COMPOSED_PINS[profile],base,provider,execution,origins
    if profile == R4_CORRESPONDENCE_PROFILE:
        if source_revision == R4_COPY_MEMO_SOURCE_REVISION:
            return R4_COPY_MEMO_PINS,R4_BASE_SELECTION,R4_PROVIDER_SELECTION,R4_EXECUTION_SELECTION,R4_ORIGINS
        if source_revision == R4_MEMO_SOURCE_REVISION:
            return R4_MEMO_PINS,R4_BASE_SELECTION,R4_PROVIDER_SELECTION,R4_EXECUTION_SELECTION,R4_ORIGINS
        if source_revision != R4_SOURCE_REVISION:
            raise ValueError('Fresh R4 C5 requires its explicit closed source revision')
        return R4_PINS,R4_BASE_SELECTION,R4_PROVIDER_SELECTION,R4_EXECUTION_SELECTION,R4_ORIGINS
    if source_revision is not None:
        revisions={PUBLIC_STREAMING_SOURCE_REVISION:PUBLIC_STREAMING_PINS,
                   CURRENT105_SOURCE_REVISION:CURRENT105_PINS,
                   CURRENT105_COMPOSED_SOURCE_REVISION:CURRENT105_COMPOSED_PINS}
        if (type(source_revision) is not str or type(profile) is not str
                or source_revision not in revisions or profile not in revisions[source_revision]):
            raise ValueError('Unknown fixed C5 source revision')
        _,base,provider,execution,origins=_selection(profile)
        return revisions[source_revision][profile],base,provider,execution,origins
    if type(profile) is str and profile == PROFILE:
        return PINS, BASE_SELECTION, PROVIDER_SELECTION, EXECUTION_SELECTION, ORIGINS
    if type(profile) is str and profile == CURRENT_PROFILE:
        return CURRENT_PINS, CURRENT_BASE_SELECTION, CURRENT_PROVIDER_SELECTION, CURRENT_EXECUTION_SELECTION, CURRENT_ORIGINS
    if type(profile) is str and profile == TASK_PROFILE:
        return TASK_PINS, TASK_BASE_SELECTION, TASK_PROVIDER_SELECTION, TASK_EXECUTION_SELECTION, TASK_ORIGINS
    if type(profile) is str and profile == CORRESPONDENCE_PROFILE:
        return CORRESPONDENCE_PINS, CORRESPONDENCE_BASE_SELECTION, TASK_PROVIDER_SELECTION, CORRESPONDENCE_EXECUTION_SELECTION, CORRESPONDENCE_ORIGINS
    raise ValueError('Unknown fixed C5 execution profile')


def _identity(info):
    return (str(info.st_dev),str(info.st_ino),info.st_mode,info.st_nlink,
            info.st_size,info.st_mtime_ns,info.st_ctime_ns,info.st_uid,info.st_gid)


def _anchor(info):
    return (str(info.st_dev),str(info.st_ino),info.st_mode,info.st_uid,info.st_gid)


def _read(name, profile=PROFILE,source_revision=None):
    pins, *_ = _selection(profile,source_revision)
    if name not in pins and name!=LOADER:raise ValueError('Unknown fixed C5 execution member')
    physical = name
    if profile == R4_CORRESPONDENCE_PROFILE and name == GATE:
        if source_revision == R4_SOURCE_REVISION:
            physical = R4_ORIGINAL_GATE_MEMBER
        elif source_revision == R4_MEMO_SOURCE_REVISION:
            physical = R4_PREFIX_GATE_MEMBER
    if name == GATE and (source_revision == R4_COMPOSED_SOURCE_REVISION
                         or (profile == R4_CORRESPONDENCE_PROFILE and source_revision == R4_COPY_MEMO_SOURCE_REVISION)):
        physical = R4_COPY_GATE_MEMBER
    historical = R4_BUILD_CACHE_PHYSICAL_HISTORY.get(name)
    if historical is not None and pins.get(name) == historical[1]:
        physical = historical[0]
    retained = R4_INITIALIZATION_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_WINDOWS_INITIALIZATION_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_WINDOWS_CAPTURE_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_HOSTED_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    if (source_revision == R5_RUNTIME_DIRECTORY_REASON_SOURCE_REVISION and name == EXECUTOR
            and pins.get(name) == R5_RUNTIME_DIRECTORY_REASON_EXECUTOR_SHA256):
        physical = R5_RUNTIME_DIRECTORY_REASON_EXECUTOR_MEMBER
    if (source_revision == R5_RUNTIME_DEFAULT_ACL_SOURCE_REVISION and name == EXECUTOR
            and pins.get(name) == R5_RUNTIME_DEFAULT_ACL_EXECUTOR_SHA256):
        physical = R5_RUNTIME_DEFAULT_ACL_EXECUTOR_MEMBER
    retained = R5_CONTINUITY_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG17_COMPOSED_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG17_OWNER_TEMPORARY_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_SCAN_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_V041_PREDECESSOR_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_N07_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_CURRENT_PHASE_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_SHARED_SUCCESSOR_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_FINAL_SUCCESSOR_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_T14_SUCCESSOR_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_5S_SUCCESSOR_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_SEALED_QUALIFIER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_STAGE_B_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_RUNTIME_QUALIFIER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    if name == COMPILER:
        if source_revision == R5_DG18_BUDGET8_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/b9fa6886/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_DISCOVERY_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/269998f7/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_PROJECTION_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/0277aa05/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_EXCLUSIVE_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/4dafd1fd/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_FENCE_BOUNDARY_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/a737b504/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_CAPTURE_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/12168958/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_STREAM_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/52ad8719/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_DECLARATION_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/7833f924/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_COMMENT_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/7161f266/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_EXTENT_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/5f6aa2e7/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_INVOCATION_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/695ea330/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_WRITERS_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/5fbd393e/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_OWNERSHIP_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/062dc0d8/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_DOMAIN_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/d518b977/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_READING_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/9400bdfe/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_WRAPPER_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/fd146549/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_ALIAS_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/7d08e648/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_APOSTROPHE_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/3f52149b/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_SCALAR_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/2999bf9f/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_BATTERY_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/a33d080c/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_CUSTODY_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/9580d3bf/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_DISCOVERY79_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/b417c92a/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_SNAPSHOT80_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/bb6c7d48/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_MEMBER81_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/d17dff30/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_LIVE82_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/113847b5/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_SCOPE83_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/0596476f/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_RECORD84_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/5a760db6/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_LAYOUT85_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/fc46cafc/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_LINE86_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/65cb432b/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_BIND87_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/c9b60ebd/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_OWNER88_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/fde341c6/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_PROOF89_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/8a903a8b/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_CHAIN90_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/a822c944/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_DOMAIN91_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/4201a69f/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_INPUT92_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/30692f64/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_NARROW93_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/be1b6e59/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_GRAMMAR94_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/614be0eb/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG18_RECEIVING95_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/060eeb1f/skills/implementaudit/scripts/compile-work-graph.py'
        if source_revision == R5_DG21_COMPOSED_SOURCE_REVISION:
            physical = 'test-support/dg21-composed-source-history/85e119a3/skills/implementaudit/scripts/compile-work-graph.py'
        physical = {'07540e7cb8123dee94ca6a0a03322648f093aedab9ca565f2d07df298ef4d331': 'test-support/dg21-composed-source-history/4023939b/skills/implementaudit/scripts/compile-work-graph.py', '4f355ec261ade6da1e0533310b784d2a4b8c5e8819f71282672d2c8ae72c7826': 'test-support/dg21-composed-source-history/e08d6600/skills/implementaudit/scripts/compile-work-graph.py'}.get(pins.get(name), physical)
    retained = R5_PRE_POSIX_POPULATION_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_PRE_EVENT_WAIT_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]

    retained = R5_DG18_LIFECYCLE_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_RECEIVING_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_SERIAL_ARCHIVE_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_SELECTED_ACTION_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_TYPED_CONTINUITY_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_ORDINARY_PROGRESS_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_FINAL_ADMISSION_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_REALHOST_0175_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_MANAGED_NAMED_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_NATIVE_COMPATIBILITY_PRIOR_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_DG18_COMPLEMENTARY_PRIOR_COMMISSION03_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    retained = R5_PRE_COMMISSION03_COMPILER_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    if name == COMPILER and pins.get(name) == 'ece3ee8ba6f6c40ced9dd46f100fed9850d28507f55829c5c50c032fe14275a2':
        physical = 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v32.py.txt'
    if name == COMPILER and pins.get(name) == 'ff2458f552e88c0220a9adaac441819521b36eafed7f660b4e7352caa300e8af':
        physical = 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v33.py.txt'
    if name == COMPILER and pins.get(name) == '4c1cbb6e45e6894824be5efb092470c9a39874ded35e7ff99abb2e9f1bd17d98':
        physical = 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v34.py.txt'
    if name == COMPILER and pins.get(name) == 'a3f7f67b9fc0c72d9876e0bb0103ba6b5f6235072b60539cde466c6e468c4c67':
        physical = 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v35.py.txt'
    if name == COMPILER and pins.get(name) == 'bc55d4ac376258ad2161e6b06a8b01f2f313ace7af19fbed90f33f1b253fd157':
        physical = 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v36.py.txt'
    if name == COMPILER and pins.get(name) == 'bc097f0ad4e27fbca90272f91f0f0d57cda7c24dbb7425344ce0a85e657ef847':
        physical = 'fixtures/work-graph-c5-inputs/r5-bwp-compiler-v37-v38.py.txt'
    if name == COMPLETION and pins.get(name) == '76ca102835bc6e766556e4241822d80d5aa5b5b2a18195feb6631edefdd80038':
        physical = 'fixtures/work-graph-c5-inputs/r5-work-graph-completion-before-bwp.py.txt'
    if name == COMPILER and pins.get(name) == '0b60c0a66266c962d81fd0d242917fbe64e1413ef0ab4fe35860a384566e1895':
        physical = 'fixtures/work-graph-c5-inputs/r5-dg18-compiler-v39.py.txt'
    retained = R5_DG18_WINDOW_CLOCK_PHYSICAL_HISTORY.get(name)
    if retained is not None and pins.get(name) == retained[1]:
        physical = retained[0]
    if (source_revision in (R5_RUNTIME_DIRECTORY_MODE_SOURCE_REVISION, R5_DG17_COMPOSED_SOURCE_REVISION,
                            R5_BUDGET5_BUILDER_SOURCE_REVISION, R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION,
                            R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION, R5_SCAN_REPAIRED_SOURCE_REVISION,
                            R5_N07_SOURCE_REVISION, R5_CURRENT_PHASE_SOURCE_REVISION,
                            R5_SHARED_SUCCESSOR_SOURCE_REVISION, R5_FINAL_SUCCESSOR_SOURCE_REVISION,
                            R5_T14_SUCCESSOR_SOURCE_REVISION, R5_5S_SUCCESSOR_SOURCE_REVISION,
                            R5_SEALED_QUALIFIER_SOURCE_REVISION, R5_STAGE_B_COMPILER_SOURCE_REVISION,
                            R5_CANONICAL02_RUNTIME_SOURCE_REVISION, R5_HOST02_RUNTIME_SOURCE_REVISION,
                            R5_IMAGE23_RUNTIME_SOURCE_REVISION, R5_IMAGE23_CACHE02_RUNTIME_SOURCE_REVISION) and name == EXECUTOR
            and pins.get(name) == R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_SHA256):
        physical = R5_RUNTIME_DIRECTORY_MODE_EXECUTOR_MEMBER
    if (source_revision in (R5_IMAGE23_ENTROPY_RUNTIME_SOURCE_REVISION,
                            R5_IMAGE23_CACHE02_ENTROPY_RUNTIME_SOURCE_REVISION) and name == EXECUTOR
            and pins.get(name) == R5_HOSTED_ENTROPY_EXECUTOR_SHA256):
        physical = R5_HOSTED_ENTROPY_EXECUTOR_MEMBER
    if (source_revision in (R5_IMAGE23_ACL_NAMESPACE_RUNTIME_SOURCE_REVISION, R5_F_CURRENT_SOURCE_REVISION, R5_BUDGET6_SOURCE_REVISION, R5_ROUTE_REF_SOURCE_REVISION, R5_DG18_WINDOW_CLOCK_SOURCE_REVISION, R5_DG18_PRINCIPAL_SOURCE_REVISION, R5_DG18_NAMED_SOURCE_REVISION, R5_DG18_COMPILER_BOUND_SOURCE_REVISION, R5_DG18_OPEN_VERIFIED_SOURCE_REVISION, R5_SSS_PACKAGE_SOURCE_REVISION, R5_BWP_UNRESOLVED_SOURCE_REVISION, R5_TRIFECTA_METADATA_SOURCE_REVISION, R5_DG18_FINAL_COMPOSED_SOURCE_REVISION, R5_DG18_CLAIM_SCOPE_SOURCE_REVISION, R5_R0007_RECURRENCE_SOURCE_REVISION, R5_DG18_R0007_COMBINED_SOURCE_REVISION, R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION, R5_COMMISSION03_CLOSURE_SOURCE_REVISION, R5_DG18_COMPLEMENTARY_SOURCE_REVISION, R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION, R5_DG18_MANAGED_NAMED_SOURCE_REVISION, R5_DG18_REALHOST_0175_SOURCE_REVISION, R5_DG18_FINAL_ADMISSION_SOURCE_REVISION, R5_DG18_ORDINARY_PROGRESS_SOURCE_REVISION, R5_DG18_TYPED_CONTINUITY_SOURCE_REVISION, R5_DG18_SELECTED_ACTION_SOURCE_REVISION, R5_DG18_SERIAL_ARCHIVE_SOURCE_REVISION, R5_DG18_RECEIVING_SOURCE_REVISION, R5_DG18_LIFECYCLE_SOURCE_REVISION, R5_COMMISSION03_POSIX_POPULATION_SOURCE_REVISION, R5_COMMISSION03_EVENT_WAIT_SOURCE_REVISION, R5_DG21_COMPOSED_SOURCE_REVISION, R5_DG18_BUDGET8_SOURCE_REVISION, R5_DG18_DISCOVERY_SOURCE_REVISION, R5_DG18_PROJECTION_SOURCE_REVISION, R5_DG18_EXCLUSIVE_SOURCE_REVISION, R5_DG18_FENCE_BOUNDARY_SOURCE_REVISION, R5_DG18_CAPTURE_SOURCE_REVISION, R5_DG18_STREAM_SOURCE_REVISION, R5_DG18_DECLARATION_SOURCE_REVISION, R5_DG18_COMMENT_SOURCE_REVISION, R5_DG18_EXTENT_SOURCE_REVISION, R5_DG18_INVOCATION_SOURCE_REVISION, R5_DG18_WRITERS_SOURCE_REVISION, R5_DG18_OWNERSHIP_SOURCE_REVISION, R5_DG18_DOMAIN_SOURCE_REVISION, R5_DG18_READING_SOURCE_REVISION, R5_DG18_WRAPPER_SOURCE_REVISION, R5_DG18_ALIAS_SOURCE_REVISION, R5_DG18_APOSTROPHE_SOURCE_REVISION, R5_DG18_SCALAR_SOURCE_REVISION, R5_DG18_BATTERY_SOURCE_REVISION, R5_DG18_CUSTODY_SOURCE_REVISION, R5_DG18_DISCOVERY79_SOURCE_REVISION, R5_DG18_SNAPSHOT80_SOURCE_REVISION, R5_DG18_MEMBER81_SOURCE_REVISION, R5_DG18_LIVE82_SOURCE_REVISION, R5_DG18_SCOPE83_SOURCE_REVISION, R5_DG18_RECORD84_SOURCE_REVISION, R5_DG18_LAYOUT85_SOURCE_REVISION, R5_DG18_LINE86_SOURCE_REVISION, R5_DG18_BIND87_SOURCE_REVISION, R5_DG18_OWNER88_SOURCE_REVISION, R5_DG18_PROOF89_SOURCE_REVISION, R5_DG18_CHAIN90_SOURCE_REVISION, R5_DG18_DOMAIN91_SOURCE_REVISION, R5_DG18_INPUT92_SOURCE_REVISION, R5_DG18_NARROW93_SOURCE_REVISION, R5_DG18_GRAMMAR94_SOURCE_REVISION, R5_DG18_RECEIVING95_SOURCE_REVISION, R5_DG18_STRUCTURE96_SOURCE_REVISION)
            and name == EXECUTOR
            and pins.get(name) == R5_HOSTED_ACL_NAMESPACE_EXECUTOR_SHA256):
        physical = R5_HOSTED_ACL_NAMESPACE_EXECUTOR_MEMBER
    path=ROOT/physical
    if not path.is_absolute() or '..' in path.parts:raise ValueError('C5 execution source alias is unsupported')
    directory=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    current=Path('/')
    ancestors={str(current):_anchor(os.fstat(directory))}
    fd=None
    try:
        for part in path.parts[1:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=directory)
            os.close(directory);directory=child;current/=part
            ancestors[str(current)]=_anchor(os.fstat(directory))
        before=os.stat(path.name,dir_fd=directory,follow_symlinks=False)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink!=1
                or stat.S_IMODE(before.st_mode) not in (0o644,0o755) or not 0<before.st_size<=MAX_SOURCE_BYTES):
            raise ValueError('C5 execution source must be a bounded ordinary single-link file')
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
        if _identity(os.fstat(fd))!=_identity(before) or os.listxattr(fd):
            raise ValueError('C5 executing source changed or has unsupported extended metadata')
        with os.fdopen(fd,'rb',closefd=False) as stream:raw=stream.read(MAX_SOURCE_BYTES+1)
        if (len(raw)!=before.st_size or _identity(os.fstat(fd))!=_identity(before)
                or _identity(os.stat(path.name,dir_fd=directory,follow_symlinks=False))!=_identity(before)):
            raise ValueError('C5 execution source changed during capture')
        return raw,_identity(before),ancestors
    finally:
        if fd is not None:os.close(fd)
        os.close(directory)


class _Engine:
    def __init__(self, profile=PROFILE,*,source_revision=None):
        self.pins,self.base_selection,self.provider_selection,self.execution_selection,self.origins=_selection(profile,source_revision)
        self.profile=profile
        self.source_revision=source_revision
        sources={};ancestors={}
        for name in (LOADER,*self.pins):
            raw,identity,observed=_read(name,self.profile,self.source_revision)
            if name in self.pins and hashlib.sha256(raw).hexdigest()!=self.pins[name]:
                raise ValueError('Unsupported fixed C5 execution member: '+name)
            for directory,value in observed.items():
                if directory in ancestors and ancestors[directory]!=value:
                    raise ValueError('C5 execution source ancestor changed during capture')
                ancestors[directory]=value
            sources[name]=(raw,identity)
        self.sources=types.MappingProxyType(sources)
        self.ancestors=types.MappingProxyType(ancestors)
        self.check()

    def check(self):
        for name,expected in self.sources.items():
            raw,identity,ancestors=_read(name,self.profile,self.source_revision)
            if (raw,identity)!=expected or any(self.ancestors[name]!=value for name,value in ancestors.items()):
                raise ValueError('Captured C5 execution source or ancestor is no longer current')

    def load(self):
        selection=json.loads(self.sources[self.execution_selection][0])
        if (selection.get('schema')!='implementaudit.c5-execution-selection.v1'
                or selection.get('profile')!=self.profile or selection.get('selection_origins')!=dict(self.origins)
                or selection.get('original_argv')!=['bash','tests/reproducible-release-asset.test.sh']):
            raise ValueError('Unsupported fixed C5 execution selection')
        if self.source_revision in (R5_TEMPLATE_POPULATION_SOURCE_REVISION, R5_RUNTIME_DIRECTORY_REASON_SOURCE_REVISION,
                                    R5_RUNTIME_DEFAULT_ACL_SOURCE_REVISION, R5_RUNTIME_DIRECTORY_MODE_SOURCE_REVISION,
                                    R5_DG17_COMPOSED_SOURCE_REVISION, R5_BUDGET5_BUILDER_SOURCE_REVISION,
                                    R5_DG17_OWNER_TEMPORARY_SOURCE_REVISION, R5_NATIVE_OWNER_PROFILE_SOURCE_REVISION,
                                    R5_SCAN_REPAIRED_SOURCE_REVISION, R5_N07_SOURCE_REVISION,
                                    R5_CURRENT_PHASE_SOURCE_REVISION, R5_SHARED_SUCCESSOR_SOURCE_REVISION,
                                    R5_FINAL_SUCCESSOR_SOURCE_REVISION, R5_T14_SUCCESSOR_SOURCE_REVISION,
                                    R5_5S_SUCCESSOR_SOURCE_REVISION, R5_SEALED_QUALIFIER_SOURCE_REVISION,
                                    R5_STAGE_B_COMPILER_SOURCE_REVISION, R5_CANONICAL02_RUNTIME_SOURCE_REVISION,
                                    R5_HOST02_RUNTIME_SOURCE_REVISION, R5_IMAGE23_RUNTIME_SOURCE_REVISION,
                                    R5_IMAGE23_CACHE02_RUNTIME_SOURCE_REVISION,
                                    R5_IMAGE23_ENTROPY_RUNTIME_SOURCE_REVISION,
                                    R5_IMAGE23_CACHE02_ENTROPY_RUNTIME_SOURCE_REVISION,
                                    R5_IMAGE23_ACL_NAMESPACE_RUNTIME_SOURCE_REVISION, R5_F_CURRENT_SOURCE_REVISION, R5_BUDGET6_SOURCE_REVISION, R5_ROUTE_REF_SOURCE_REVISION, R5_DG18_WINDOW_CLOCK_SOURCE_REVISION, R5_DG18_PRINCIPAL_SOURCE_REVISION, R5_DG18_NAMED_SOURCE_REVISION, R5_DG18_COMPILER_BOUND_SOURCE_REVISION, R5_DG18_OPEN_VERIFIED_SOURCE_REVISION, R5_SSS_PACKAGE_SOURCE_REVISION, R5_BWP_UNRESOLVED_SOURCE_REVISION, R5_TRIFECTA_METADATA_SOURCE_REVISION, R5_DG18_FINAL_COMPOSED_SOURCE_REVISION, R5_DG18_CLAIM_SCOPE_SOURCE_REVISION, R5_R0007_RECURRENCE_SOURCE_REVISION, R5_DG18_R0007_COMBINED_SOURCE_REVISION, R5_R0010_RELEASE_IDENTITY_SOURCE_REVISION, R5_COMMISSION03_CLOSURE_SOURCE_REVISION, R5_DG18_COMPLEMENTARY_SOURCE_REVISION, R5_DG18_NATIVE_COMPATIBILITY_SOURCE_REVISION, R5_DG18_MANAGED_NAMED_SOURCE_REVISION, R5_DG18_REALHOST_0175_SOURCE_REVISION, R5_DG18_FINAL_ADMISSION_SOURCE_REVISION, R5_DG18_ORDINARY_PROGRESS_SOURCE_REVISION, R5_DG18_TYPED_CONTINUITY_SOURCE_REVISION, R5_DG18_SELECTED_ACTION_SOURCE_REVISION, R5_DG18_SERIAL_ARCHIVE_SOURCE_REVISION, R5_DG18_RECEIVING_SOURCE_REVISION, R5_DG18_LIFECYCLE_SOURCE_REVISION, R5_COMMISSION03_POSIX_POPULATION_SOURCE_REVISION, R5_COMMISSION03_EVENT_WAIT_SOURCE_REVISION, R5_DG21_COMPOSED_SOURCE_REVISION, R5_DG18_BUDGET8_SOURCE_REVISION, R5_DG18_DISCOVERY_SOURCE_REVISION, R5_DG18_PROJECTION_SOURCE_REVISION, R5_DG18_EXCLUSIVE_SOURCE_REVISION, R5_DG18_FENCE_BOUNDARY_SOURCE_REVISION, R5_DG18_CAPTURE_SOURCE_REVISION, R5_DG18_STREAM_SOURCE_REVISION, R5_DG18_DECLARATION_SOURCE_REVISION, R5_DG18_COMMENT_SOURCE_REVISION, R5_DG18_EXTENT_SOURCE_REVISION, R5_DG18_INVOCATION_SOURCE_REVISION, R5_DG18_WRITERS_SOURCE_REVISION, R5_DG18_OWNERSHIP_SOURCE_REVISION, R5_DG18_DOMAIN_SOURCE_REVISION, R5_DG18_READING_SOURCE_REVISION, R5_DG18_WRAPPER_SOURCE_REVISION, R5_DG18_ALIAS_SOURCE_REVISION, R5_DG18_APOSTROPHE_SOURCE_REVISION, R5_DG18_SCALAR_SOURCE_REVISION, R5_DG18_BATTERY_SOURCE_REVISION, R5_DG18_CUSTODY_SOURCE_REVISION, R5_DG18_DISCOVERY79_SOURCE_REVISION, R5_DG18_SNAPSHOT80_SOURCE_REVISION, R5_DG18_MEMBER81_SOURCE_REVISION, R5_DG18_LIVE82_SOURCE_REVISION, R5_DG18_SCOPE83_SOURCE_REVISION, R5_DG18_RECORD84_SOURCE_REVISION, R5_DG18_LAYOUT85_SOURCE_REVISION, R5_DG18_LINE86_SOURCE_REVISION, R5_DG18_BIND87_SOURCE_REVISION, R5_DG18_OWNER88_SOURCE_REVISION, R5_DG18_PROOF89_SOURCE_REVISION, R5_DG18_CHAIN90_SOURCE_REVISION, R5_DG18_DOMAIN91_SOURCE_REVISION, R5_DG18_INPUT92_SOURCE_REVISION, R5_DG18_NARROW93_SOURCE_REVISION, R5_DG18_GRAMMAR94_SOURCE_REVISION, R5_DG18_RECEIVING95_SOURCE_REVISION, R5_DG18_STRUCTURE96_SOURCE_REVISION):
            validate_git_directory_selection_v1(selection)
        # The unchanged data reader names its historical logical fixture key.
        # This explicit map binds that key to the separately captured execution
        # selection. The old physical selection/default loader remain untouched.
        base_sources=dict(self.sources)
        base_sources[self.origins['base_logical_key']]=self.sources[self.base_selection]
        base_sources=types.MappingProxyType(base_sources)
        provider_sources=dict(self.sources)
        provider_sources[PROVIDER_SELECTION]=self.sources[self.provider_selection]
        provider_sources=types.MappingProxyType(provider_sources)
        modules={}
        for name in (PREFIX,BASE,PROVIDER,QUALIFIER,EVENT,COMPLETION,GATE,EXECUTOR):
            self.check()
            module=types.ModuleType('_fixed_genuine_c5_'+Path(name).stem.replace('-','_'))
            module.__file__=str(ROOT/name);module.__package__=''
            if name==BASE:
                module._R0035_C5_INPUT_CAPTURE=dict(prefix=modules[PREFIX],sources=base_sources,check=self.check)
            elif name==PROVIDER:
                module._R0035_C5_PROVIDER_CAPTURE=dict(prefix=modules[PREFIX],base=modules[BASE],sources=provider_sources,check=self.check)
            elif name==QUALIFIER:
                module._R0035_EFFECT_SOURCE_CAPTURE=dict(driver=self.sources[QUALIFIER][0],compiler=self.sources[COMPILER][0],
                    expected_compiler_sha256=self.pins[COMPILER])
            elif name==GATE:
                module._R0035_C5_LIVE_GATE_CAPTURE=dict(capture=modules[EVENT],completion=modules[COMPLETION],
                    compiler_sha256=self.pins[COMPILER],check=self.check)
            elif name==EXECUTOR:
                module._R0035_C5_EXECUTOR_CAPTURE=dict(prefix=modules[PREFIX],base=modules[BASE],provider=modules[PROVIDER],
                    gate=modules[GATE],qualifier=modules[QUALIFIER],sources=self.sources,check=self.check,
                    root=str(ROOT),selection=selection)
            try:exec(compile(self.sources[name][0],module.__file__,'exec'),module.__dict__)
            finally:self.check()
            modules[name]=module
        return modules[EXECUTOR]


def create_genuine_c5_session(source_root,output,*,expected_source):
    """Create one fixed local execution owner, never import a prior result.

    expected_source is exact post-commit comparison data from the separately
    reviewed outer envelope. The executor binds it to captured Git bytes and
    actual INIT/clone observations; it cannot grant execution or native authority.
    """
    return _Engine().load().GenuineC5Session(source_root,output,expected_source=expected_source)


def create_current_composite_c5_session_v1(source_root,output,*,expected_source):
    """Select the one current source/provider profile; execution needs its actual inputs.

    This explicit entry preserves the original default. The fixed public provider
    path and exact bytes must exist; selection supplies no execution authority.
    """
    return _Engine(CURRENT_PROFILE).load().GenuineC5Session(source_root,output,expected_source=expected_source)


def create_sol_task_c5_session_v1(source_root,output,*,expected_source):
    """Explicit closed task tuple; no native/root authority or old-scope promotion."""
    return _Engine(TASK_PROFILE).load().GenuineC5Session(source_root,output,expected_source=expected_source)


def create_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Exactly two fresh originals in one held image; no old-session replay."""
    return _Engine(CORRESPONDENCE_PROFILE).load().GenuineC5Session(source_root,output,expected_source=expected_source)


def create_public_streaming_source_current_composite_c5_session_v1(source_root,output,*,expected_source):
    """Public source tuple; unchanged current-composite runtime selection."""
    return _Engine(CURRENT_PROFILE,source_revision=PUBLIC_STREAMING_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_public_streaming_source_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Public source tuple; unchanged two-original correspondence policy."""
    return _Engine(CORRESPONDENCE_PROFILE,source_revision=PUBLIC_STREAMING_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_current105_source_current_composite_c5_session_v1(source_root,output,*,expected_source):
    """Exact current105 source integration; unchanged current-composite runtime."""
    return _Engine(CURRENT_PROFILE,source_revision=CURRENT105_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_current105_source_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Exact current105 source integration; unchanged two-original policy."""
    return _Engine(CORRESPONDENCE_PROFILE,source_revision=CURRENT105_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_current105_composed_source_current_composite_c5_session_v2(source_root,output,*,expected_source):
    """Exact composed compiler successor; unchanged current-composite runtime."""
    return _Engine(CURRENT_PROFILE,source_revision=CURRENT105_COMPOSED_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_current105_composed_source_correspondence_c5_session_v2(source_root,output,*,expected_source):
    """Exact composed compiler successor; unchanged two-original policy."""
    return _Engine(CORRESPONDENCE_PROFILE,source_revision=CURRENT105_COMPOSED_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_current_host_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Fresh real provider/current-host pair; unchanged120s whole-pair bound."""
    return _Engine(R4_CORRESPONDENCE_PROFILE,source_revision=R4_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_guarded_prefix_correspondence_c5_session_v2(source_root,output,*,expected_source):
    """Explicit guarded-prefix successor; no old tuple or deadline is changed."""
    return _Engine(R4_CORRESPONDENCE_PROFILE,source_revision=R4_MEMO_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_guarded_source_copy_correspondence_c5_session_v3(source_root,output,*,expected_source):
    """Explicit guarded copy-proof successor; unchanged complete final receiving."""
    return _Engine(R4_CORRESPONDENCE_PROFILE,source_revision=R4_COPY_MEMO_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_composed_source_current_c5_session_v4(source_root,output,*,expected_source):
    """Exact R4 composed source; existing execution/runtime bounds unchanged."""
    return _Engine(CURRENT_PROFILE,source_revision=R4_COMPOSED_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_composed_source_correspondence_c5_session_v4(source_root,output,*,expected_source):
    """Exact R4 composed source; existing execution/runtime bounds unchanged."""
    return _Engine(CORRESPONDENCE_PROFILE,source_revision=R4_COMPOSED_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_composed_source_owned_correspondence_c5_session_v4(source_root,output,*,expected_source):
    """Exact R4 composed source; existing execution/runtime bounds unchanged."""
    return _Engine(R4_CORRESPONDENCE_PROFILE,source_revision=R4_COMPOSED_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_guarded_prefix_result_correspondence_c5_session_v5(source_root,output,*,expected_source):
    """Explicit identical-prefix proof reuse; all live byte/identity guards remain."""
    return _Engine(R4_CORRESPONDENCE_PROFILE,source_revision=R4_PREFIX_RESULT_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_build_local_compression_correspondence_c5_session_v6(source_root,output,*,expected_source):
    """Exact new package builder; original scripts and all execution limits unchanged."""
    return _Engine(R4_BUILD_CACHE_PROFILE,source_revision=R4_BUILD_CACHE_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r4_initialized_source_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Exact initialization-repaired source; original two-process limits remain unchanged."""
    return _Engine(R4_BUILD_CACHE_PROFILE,source_revision=R4_INITIALIZATION_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r5_windows_initialized_source_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Exact initialization-repaired source; original two-process limits remain unchanged."""
    return _Engine(R4_BUILD_CACHE_PROFILE,source_revision=R5_WINDOWS_INITIALIZATION_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r5_windows_capture_source_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Exact capture-repaired source; original two-process limits remain unchanged."""
    return _Engine(R4_BUILD_CACHE_PROFILE,source_revision=R5_WINDOWS_CAPTURE_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r5_hosted_ubuntu24_correspondence_c5_session_v1(source_root,output,*,expected_source):
    """Prospective exact linked runtime; whole-operation qualification remains separate.

    This selects no historical result and changes no old profile. The caller
    must own fresh hosted custody, preserve the selected producer watchdog,
    and measure the enclosing interval separately without relabeling it.
    """
    return _Engine(R5_HOSTED_PROFILE,source_revision=R5_HOSTED_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r5_hosted_ubuntu24_qualifier_repair_c5_session_v2(source_root,output,*,expected_source):
    """Select the exact repaired qualifier with unchanged hosted image limits.

    This is a new source tuple, not historical acceptance or live custody.
    Fresh complete operation and same-owner receiving remain mandatory.
    """
    return _Engine(R5_HOSTED_PROFILE,source_revision=R5_QUALIFIER_REPAIR_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r5_hosted_ubuntu24_continuity_receiver_c5_session_v3(source_root,output,*,expected_source):
    """Select the exact current receiver-bound compiler and repaired qualifier.

    Historical source tuples retain their own refusal behavior and evidence.
    Fresh operation, image and same-owner receiving remain required.
    """
    return _Engine(R5_HOSTED_PROFILE,source_revision=R5_CONTINUITY_RECEIVER_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)


def create_r5_hosted_ubuntu24_inner_capture_c5_session_v4(source_root,output,*,expected_source):
    """Select the exact inner-capture owner; earlier source revisions stay fixed.

    No image, resource, privilege, currentness or receiving guard changes.
    Fresh original operation and same-owner receiving remain required.
    """
    return _Engine(R5_HOSTED_PROFILE,source_revision=R5_INNER_CAPTURE_SOURCE_REVISION).load().GenuineC5Session(
        source_root,output,expected_source=expected_source)
