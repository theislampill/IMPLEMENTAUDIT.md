#!/usr/bin/env python3
"""Repository-only exact-source transports for fixed readonly owner calls.

This internal adapter does not decide currentness or authenticate supplied Python
objects. Its fixed caller must load these exact bytes and acquire the complete selected source
bytes through the existing held-source owner. Unknown source populations refuse;
the old qualified two-source optimisation is a different caller-owned path.

Sealed memfds feed linked files in a namespace-private filesystem, remounted
readonly before any owner runs. Direct memfd/--ro-bind-data mounts have link count
zero and are incompatible with the unchanged custody owners. A private root and
source subtree prevent a host-side parent replacement redirecting nested source
reopens. Repository/common-directory binds retain the real declared paths/cwd.
Private sealed python/python3 wrappers force isolated, no-site, no-bytecode
startup even after the unchanged owner rebuilds its environment. Their readonly
host-binary alias keeps sys.executable's parent in the owner's rebuilt PATH.

This is a trusted readonly helper profile, not a generic hostile-code executor or
an effect interlock. Host Python/Bash/Git and their root-owned system libraries
remain trusted. The host /proc is bound readonly; no new proc filesystem or host
policy change is attempted. Unsupported hosts, missing bwrap, and failed namespace
creation are typed refusals. The separate original14 branch retains published Windows held-file semantics;
positive Windows host qualification and native admission remain separate.
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import contextlib
import signal
import stat
import subprocess
import time


# Qualification of this bounded transport only; no owner or shortcut pin changes.
SOURCE_PROFILE_V1 = (
    ("claim-run.sh", 17368, "50e2417a05007b34f38417fb891c8e6f806c7df25d008659939f2dc08b2a0383", 0o644),
    ("validate-run-root.sh", 61001, "d8b046b5417dce13ed66a5ac5fffaf3d18fae40c97d42aef8b38470500d575a6", 0o644),
    ("claim-run-rotation.py", 103754, "6f62f57d3a5873570161022e2ccc04cdb061655fa338bcb2c5ea1624b80454ca", 0o644),
    ("rotate-canonical-state.py", 92941, "7989a08128fedabe531fc92114baff755e77e08aebea547253793b625496bb26", 0o755),
    ("canonical_hot_projection.py", 57891, "fe733b91dff4f031ed3ab80761d669de59c0270cd7f85325a14a2d47f9ba5276", 0o755),
    ("canonical_custody.py", 33629, "bfa07f0088f2df7b8c1196ccd149ebf8c6874337b35ac9a9c91ac51367a7fb1f", 0o755),
)
# Exact published sources and reviewed receiving compositions; no admission.
SOURCE_PROFILES_V1 = {
    'main-r0035': (
        ('claim-run.sh', 17368, '50e2417a05007b34f38417fb891c8e6f806c7df25d008659939f2dc08b2a0383', 0o644),
        ('validate-run-root.sh', 61001, 'd8b046b5417dce13ed66a5ac5fffaf3d18fae40c97d42aef8b38470500d575a6', 0o644),
        ('claim-run-rotation.py', 103754, '6f62f57d3a5873570161022e2ccc04cdb061655fa338bcb2c5ea1624b80454ca', 0o644),
        ('rotate-canonical-state.py', 92941, '7989a08128fedabe531fc92114baff755e77e08aebea547253793b625496bb26', 0o755),
        ('canonical_hot_projection.py', 57891, 'fe733b91dff4f031ed3ab80761d669de59c0270cd7f85325a14a2d47f9ba5276', 0o755),
        ('canonical_custody.py', 33629, 'bfa07f0088f2df7b8c1196ccd149ebf8c6874337b35ac9a9c91ac51367a7fb1f', 0o755),
    ),
    'r0035-r0033-r0037': (
        ('claim-run.sh', 17368, '50e2417a05007b34f38417fb891c8e6f806c7df25d008659939f2dc08b2a0383', 0o644),
        ('validate-run-root.sh', 96597, '77f324a5d87f49dbd870e9fdc23d2e4d252d2bdb4244d523408245fbd6dbbbb3', 0o644),
        ('claim-run-rotation.py', 103754, '6f62f57d3a5873570161022e2ccc04cdb061655fa338bcb2c5ea1624b80454ca', 0o644),
        ('rotate-canonical-state.py', 92941, '7989a08128fedabe531fc92114baff755e77e08aebea547253793b625496bb26', 0o755),
        ('canonical_hot_projection.py', 57891, 'fe733b91dff4f031ed3ab80761d669de59c0270cd7f85325a14a2d47f9ba5276', 0o755),
        ('canonical_custody.py', 33629, 'bfa07f0088f2df7b8c1196ccd149ebf8c6874337b35ac9a9c91ac51367a7fb1f', 0o755),
    ),
    'main-r0035-r002e-custody': (
        ('claim-run.sh', 17368, '50e2417a05007b34f38417fb891c8e6f806c7df25d008659939f2dc08b2a0383', 0o644),
        ('validate-run-root.sh', 61001, 'd8b046b5417dce13ed66a5ac5fffaf3d18fae40c97d42aef8b38470500d575a6', 0o644),
        ('claim-run-rotation.py', 104704, 'f6e6d93c9ca103c21ce4f316ec7688f2e3750749d074e22f0ed16d3f612fa795', 0o644),
        ('rotate-canonical-state.py', 92941, '7989a08128fedabe531fc92114baff755e77e08aebea547253793b625496bb26', 0o755),
        ('canonical_hot_projection.py', 57891, 'fe733b91dff4f031ed3ab80761d669de59c0270cd7f85325a14a2d47f9ba5276', 0o755),
        ('canonical_custody.py', 33629, 'bfa07f0088f2df7b8c1196ccd149ebf8c6874337b35ac9a9c91ac51367a7fb1f', 0o755),
    ),
    'r0035-r0033-r0037-r002e-custody': (
        ('claim-run.sh', 17368, '50e2417a05007b34f38417fb891c8e6f806c7df25d008659939f2dc08b2a0383', 0o644),
        ('validate-run-root.sh', 96597, '77f324a5d87f49dbd870e9fdc23d2e4d252d2bdb4244d523408245fbd6dbbbb3', 0o644),
        ('claim-run-rotation.py', 104704, 'f6e6d93c9ca103c21ce4f316ec7688f2e3750749d074e22f0ed16d3f612fa795', 0o644),
        ('rotate-canonical-state.py', 92941, '7989a08128fedabe531fc92114baff755e77e08aebea547253793b625496bb26', 0o755),
        ('canonical_hot_projection.py', 57891, 'fe733b91dff4f031ed3ab80761d669de59c0270cd7f85325a14a2d47f9ba5276', 0o755),
        ('canonical_custody.py', 33629, 'bfa07f0088f2df7b8c1196ccd149ebf8c6874337b35ac9a9c91ac51367a7fb1f', 0o755),
    ),
    'r0035-r0039': (
        ('claim-run.sh', 17632, '78c6391743132b5265d415bf73435cb0ee11f3e32d09d8b280018e949745e5ac', 0o644),
        ('validate-run-root.sh', 61188, '73bce773c2fa43aa1f42584121824b8179356ca6bf6348c6e10492e2f128313d', 0o644),
        ('claim-run-rotation.py', 213510, 'f2cb06e57e1b46dd7e679019acc780b7ffbfeaf21516cf53e5e0fb14eae90660', 0o644),
        ('rotate-canonical-state.py', 125155, 'c505832360e0e245aca51d1c14ee8c9d9c330d0300684a77aa6c5bd8803bad74', 0o755),
        ('canonical_hot_projection.py', 58417, 'b3fd58cef5bf79cbd8f109b352a9b80c230127bf35db0dbac2ef41a7490d967f', 0o755),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 0o755),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 0o644),
    ),
    'r0035-r0039-r0033-r0037': (
        ('claim-run.sh', 17632, '78c6391743132b5265d415bf73435cb0ee11f3e32d09d8b280018e949745e5ac', 0o644),
        ('validate-run-root.sh', 96784, '23afb71f4e6660301912d97142ad087391e0308d828fecce8e45b5e2aae8b295', 0o644),
        ('claim-run-rotation.py', 213510, 'f2cb06e57e1b46dd7e679019acc780b7ffbfeaf21516cf53e5e0fb14eae90660', 0o644),
        ('rotate-canonical-state.py', 125155, 'c505832360e0e245aca51d1c14ee8c9d9c330d0300684a77aa6c5bd8803bad74', 0o755),
        ('canonical_hot_projection.py', 58417, 'b3fd58cef5bf79cbd8f109b352a9b80c230127bf35db0dbac2ef41a7490d967f', 0o755),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 0o755),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 0o644),
    ),
    'r0035-r0039-7a89': (
        ('claim-run.sh', 17632, '78c6391743132b5265d415bf73435cb0ee11f3e32d09d8b280018e949745e5ac', 0o644),
        ('validate-run-root.sh', 61188, '73bce773c2fa43aa1f42584121824b8179356ca6bf6348c6e10492e2f128313d', 0o644),
        ('claim-run-rotation.py', 245953, '36da48d5e81218ff020c5fdb85fe0797e19a61459b4c167f137109e279e7f7aa', 0o644),
        ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 0o755),
        ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 0o755),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 0o755),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 0o644),
    ),
    'r0035-r0039-7a89-r0033-r0037': (
        ('claim-run.sh', 17632, '78c6391743132b5265d415bf73435cb0ee11f3e32d09d8b280018e949745e5ac', 0o644),
        ('validate-run-root.sh', 96784, '23afb71f4e6660301912d97142ad087391e0308d828fecce8e45b5e2aae8b295', 0o644),
        ('claim-run-rotation.py', 245953, '36da48d5e81218ff020c5fdb85fe0797e19a61459b4c167f137109e279e7f7aa', 0o644),
        ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 0o755),
        ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 0o755),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 0o755),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 0o644),
    ),
    'r0039-original14-windows': (
        ('claim-run.sh', 99730, '405ab3853dfb88c007ea2f8f8dd98fb8e9c6e77552b172f2f71a8751364ea20f', None),
        ('validate-run-root.sh', 61188, '73bce773c2fa43aa1f42584121824b8179356ca6bf6348c6e10492e2f128313d', None),
        ('claim-run-rotation.py', 213510, 'f2cb06e57e1b46dd7e679019acc780b7ffbfeaf21516cf53e5e0fb14eae90660', None),
        ('rotate-canonical-state.py', 125155, 'c505832360e0e245aca51d1c14ee8c9d9c330d0300684a77aa6c5bd8803bad74', None),
        ('canonical_hot_projection.py', 58417, 'b3fd58cef5bf79cbd8f109b352a9b80c230127bf35db0dbac2ef41a7490d967f', None),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
        ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
    ),
    'r0039-original14-windows-7a89': (
        ('claim-run.sh', 99730, '405ab3853dfb88c007ea2f8f8dd98fb8e9c6e77552b172f2f71a8751364ea20f', None),
        ('validate-run-root.sh', 61188, '73bce773c2fa43aa1f42584121824b8179356ca6bf6348c6e10492e2f128313d', None),
        ('claim-run-rotation.py', 245953, '36da48d5e81218ff020c5fdb85fe0797e19a61459b4c167f137109e279e7f7aa', None),
        ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
        ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
        ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
    ),
    'r0039-original14-windows-r0033-r0037': (
        ('claim-run.sh', 99730, '405ab3853dfb88c007ea2f8f8dd98fb8e9c6e77552b172f2f71a8751364ea20f', None),
        ('validate-run-root.sh', 96784, '23afb71f4e6660301912d97142ad087391e0308d828fecce8e45b5e2aae8b295', None),
        ('claim-run-rotation.py', 213510, 'f2cb06e57e1b46dd7e679019acc780b7ffbfeaf21516cf53e5e0fb14eae90660', None),
        ('rotate-canonical-state.py', 125155, 'c505832360e0e245aca51d1c14ee8c9d9c330d0300684a77aa6c5bd8803bad74', None),
        ('canonical_hot_projection.py', 58417, 'b3fd58cef5bf79cbd8f109b352a9b80c230127bf35db0dbac2ef41a7490d967f', None),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
        ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
    ),
    'r0039-original14-windows-7a89-r0033-r0037': (
        ('claim-run.sh', 99730, '405ab3853dfb88c007ea2f8f8dd98fb8e9c6e77552b172f2f71a8751364ea20f', None),
        ('validate-run-root.sh', 96784, '23afb71f4e6660301912d97142ad087391e0308d828fecce8e45b5e2aae8b295', None),
        ('claim-run-rotation.py', 245953, '36da48d5e81218ff020c5fdb85fe0797e19a61459b4c167f137109e279e7f7aa', None),
        ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
        ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
        ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
    ),
    # Reviewed R0039 projection-bound original14 source only; no host admission.
    'r0039-original14-windows-projection-bound-v1': (
        ('claim-run.sh', 99730, '405ab3853dfb88c007ea2f8f8dd98fb8e9c6e77552b172f2f71a8751364ea20f', None),
        ('validate-run-root.sh', 61188, '73bce773c2fa43aa1f42584121824b8179356ca6bf6348c6e10492e2f128313d', None),
        ('claim-run-rotation.py', 246657, '4dbbd07b5a792289c13c1225a8099900682b3657396f60f4b74867502cbadf97', None),
        ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
        ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
        ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
    ),
    # Exact R0039 captured-companion source; original14 host custody remains required.
    'r0039-original14-windows-captured-companion-v1': (
        ('claim-run.sh', 104155, 'bd0c6d2ab1ec8f695fe34e459b25d9344e11c5930d3f62d0919b29d9bc4a44ee', None),
        ('validate-run-root.sh', 61188, '73bce773c2fa43aa1f42584121824b8179356ca6bf6348c6e10492e2f128313d', None),
        ('claim-run-rotation.py', 246657, '4dbbd07b5a792289c13c1225a8099900682b3657396f60f4b74867502cbadf97', None),
        ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
        ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
        ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
        ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
        ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
    ),
    # Exact R0035 captured-companion core; old source domains remain distinct.
    'r0035-core-captured-companion-v1': (
        ('claim-run.sh', 21636, '35232762fdd76d000bcca774a0f6f53f3d26dfb9229d9795d397b81d7ef8483e', 0o644),
        ('validate-run-root.sh', 61001, 'd8b046b5417dce13ed66a5ac5fffaf3d18fae40c97d42aef8b38470500d575a6', 0o644),
        ('claim-run-rotation.py', 103754, '6f62f57d3a5873570161022e2ccc04cdb061655fa338bcb2c5ea1624b80454ca', 0o644),
        ('rotate-canonical-state.py', 92941, '7989a08128fedabe531fc92114baff755e77e08aebea547253793b625496bb26', 0o755),
        ('canonical_hot_projection.py', 57891, 'fe733b91dff4f031ed3ab80761d669de59c0270cd7f85325a14a2d47f9ba5276', 0o755),
        ('canonical_custody.py', 33629, 'bfa07f0088f2df7b8c1196ccd149ebf8c6874337b35ac9a9c91ac51367a7fb1f', 0o755),
    ),
}
# Exact composite source selection only; no native qualification is conferred.
SOURCE_PROFILES_V1["composite-20261025-original14"] = (('claim-run.sh', 104155, 'bd0c6d2ab1ec8f695fe34e459b25d9344e11c5930d3f62d0919b29d9bc4a44ee', None), ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', None), ('claim-run-rotation.py', 246657, '4dbbd07b5a792289c13c1225a8099900682b3657396f60f4b74867502cbadf97', None), ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None))
# Exact current core: existing POSIX three-read-command domain only.
# It has no combined observe command and receives no Windows/original14 credit.
SOURCE_PROFILES_V1["composite-20261025-core-posix-reads"] = (
    ('claim-run.sh', 22057, '7402bc1b77db0009746b10e8a97b19e680d2ad24b5eb91c5c9b4918409d4f7f6', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 246657, '4dbbd07b5a792289c13c1225a8099900682b3657396f60f4b74867502cbadf97', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact new core; existing three read commands only, no native/history grant.
SOURCE_PROFILES_V1["composite-20261025-core-retained-history-v1"] = (
    ('claim-run.sh', 22199, '34054952e3bbf13ae6ca381d4cf0d9d72bccaed10c8dd879de9351f5c0e2594b', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 258400, '27ae194fc92a37bd12e0fe378ffc07f788a3bffec28ebd1c0a5e3c8e1c73695e', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# DG07 nonblocking self-binder; prior source profiles remain unchanged.
SOURCE_PROFILES_V1["composite-20261026-core-binder-v1"] = (
    ('claim-run.sh', 22199, '7d257a9b3502a78d458f80bd0c20fe4594b049a93c819aa3bc91de577bfa34af', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 259408, '551b1a798161fdd20cb9eebd56fb1d8a0245ec48a74f05b29f6253d8228c49cb', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# DG07 consistent Python selection; prior source profiles remain unchanged.
SOURCE_PROFILES_V1["composite-20261026-core-python-selection-v1"] = (
    ('claim-run.sh', 30189, '23b828f298c3f21b86d9f7a2228d74ffb34d67d7b7bedc34ceca2ad754d2cbe7', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 259408, '551b1a798161fdd20cb9eebd56fb1d8a0245ec48a74f05b29f6253d8228c49cb', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact CAS phase owner; historical profiles and native authority remain unchanged.
SOURCE_PROFILES_V1["composite-20261026-core-cas-phases-v1"] = (
    ('claim-run.sh', 31259, 'a3ecb4d56f8b12fcfc7237906f6547bd2205b1c04cf1c843d2782c86c67ee798', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 259408, '551b1a798161fdd20cb9eebd56fb1d8a0245ec48a74f05b29f6253d8228c49cb', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Current preparation template binding; historical source domains remain unchanged.
SOURCE_PROFILES_V1['composite-20261026-core-preparation-template-v1'] = (
    ('claim-run.sh', 31259, 'cee4c3225be8df9c62fcc8adb4c1af18a38bd1237adac39b0ce5d5a1bce47765', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 259408, '8edf14f8aea58573c1eb8a3a2bd6a42394aa8ea419217606994c81b1ba162ca9', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
SOURCE_PROFILES_V1['composite-20261026-original14-preparation-template-v1'] = (
    ('claim-run.sh', 104155, '322f17d86170e34788833a619586e8cb9fcc066a70933342ad3f28f036446d0d', None),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', None),
    ('claim-run-rotation.py', 246657, '31e30b564e83db80c11c18b3bf83eab9d901bf089af7dd7ebd2e7d823f5105f8', None),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
)
# Current DG08 source-only bindings; all historical domains remain exact.
SOURCE_PROFILES_V1['composite-20261027-core-dg08-source-v1'] = (
    ('claim-run.sh', 31259, 'e1b686be7aba7da12163810e1c99c0033bad2ec949bdc5436fb177ba2491a790', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 259408, '348c492cafdb3ed7d41f360ff8c219316257bdd18c4e4f22646aa7e66cb84d9e', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
SOURCE_PROFILES_V1['composite-20261027-original14-dg08-source-v1'] = (
    ('claim-run.sh', 104155, 'd7db3595bfdd6b79e822375df5744597111148315cce6c980dc063792774dc36', None),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', None),
    ('claim-run-rotation.py', 246657, '4a4dc5a997f3d485c7c43be31cb45818907e1685c8506fbabcb8bcee0872aed6', None),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
)
# Current DG08 source-only bindings; all historical domains remain exact.
SOURCE_PROFILES_V1['composite-20261027-core-dg08-acquisition-v1'] = (
    ('claim-run.sh', 31259, '0d1829770e3ce8da613cb48646391fc65641636ac4cd42a97149b3e8f57750b9', 420),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', 420),
    ('claim-run-rotation.py', 259408, 'c91e7c3aa243919c4cdb398f999f28734f1a630511a99f6b1aa9dc477b2fae3c', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
SOURCE_PROFILES_V1['composite-20261027-original14-dg08-acquisition-v1'] = (
    ('claim-run.sh', 104155, '5cca165879cb272a8cb494fcdc12ac461ec53c4d9c95fcb13882ea44397be529', None),
    ('validate-run-root.sh', 113863, '66c0f6d3df8c0f1702864055f3fcc4ee3cf5403982de81fba71389cdc5860283', None),
    ('claim-run-rotation.py', 246657, '908cce5054dc23a9e74b6af695204fc6d9889681611311c7136f087fe0be1663', None),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
)
# Current closure-parser bindings only; retained domains keep their exact bytes.
SOURCE_PROFILES_V1['composite-20261028-core-dg17-ledger-v1'] = (
    ('claim-run.sh', 31259, '0d1829770e3ce8da613cb48646391fc65641636ac4cd42a97149b3e8f57750b9', 420),
    ('validate-run-root.sh', 114294, 'e7a20d7d5eab497338327814367fe8c7221a35cfe61bdfaadd91d84101f0d250', 420),
    ('claim-run-rotation.py', 259408, 'c91e7c3aa243919c4cdb398f999f28734f1a630511a99f6b1aa9dc477b2fae3c', 420),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
SOURCE_PROFILES_V1['composite-20261028-original14-dg17-ledger-v1'] = (
    ('claim-run.sh', 104155, '5cca165879cb272a8cb494fcdc12ac461ec53c4d9c95fcb13882ea44397be529', None),
    ('validate-run-root.sh', 114294, 'e7a20d7d5eab497338327814367fe8c7221a35cfe61bdfaadd91d84101f0d250', None),
    ('claim-run-rotation.py', 246657, '908cce5054dc23a9e74b6af695204fc6d9889681611311c7136f087fe0be1663', None),
    ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
)
# Current terminal-inventory owner binding; historical subjects remain unchanged.
SOURCE_PROFILES_V1['composite-20261028-terminal-inventory-v1-core'] = (('claim-run.sh', 31259, '7cfd59d8569ad04221cd4779a803dfc451d5e47b2d4674ad657090564c6c174d', 420), ('validate-run-root.sh', 114294, 'e7a20d7d5eab497338327814367fe8c7221a35cfe61bdfaadd91d84101f0d250', 420), ('claim-run-rotation.py', 259408, '1c70c0612bad4b2311bb89ddad60484937b5d195bf98380c3ef3e0d30d6cd94b', 420), ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493))
# Current terminal-inventory owner binding; historical subjects remain unchanged.
SOURCE_PROFILES_V1['composite-20261028-terminal-inventory-v1-original14'] = (('claim-run.sh', 104155, '10baf97b4c773d8ac386627a455bb480e8353ccfdb909fc5253d3ac4c65ecd0f', None), ('validate-run-root.sh', 114294, 'e7a20d7d5eab497338327814367fe8c7221a35cfe61bdfaadd91d84101f0d250', None), ('claim-run-rotation.py', 246657, 'bc862f87428e86c608ddc5fe31ad8a3e2c8324b52c09ba379163db160ad70e93', None), ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None))
# DG10 current Windows transport binding; all historical subjects retained.
SOURCE_PROFILES_V1['composite-20261028-dg10-native-stop-v1-core'] = (('claim-run.sh', 31259, '7cfd59d8569ad04221cd4779a803dfc451d5e47b2d4674ad657090564c6c174d', 420), ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', 420), ('claim-run-rotation.py', 259408, '1c70c0612bad4b2311bb89ddad60484937b5d195bf98380c3ef3e0d30d6cd94b', 420), ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', 493), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493))
# DG10 current Windows transport binding; all historical subjects retained.
SOURCE_PROFILES_V1['composite-20261028-dg10-native-stop-v1-original14'] = (('claim-run.sh', 104155, '10baf97b4c773d8ac386627a455bb480e8353ccfdb909fc5253d3ac4c65ecd0f', None), ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', None), ('claim-run-rotation.py', 246657, 'bc862f87428e86c608ddc5fe31ad8a3e2c8324b52c09ba379163db160ad70e93', None), ('rotate-canonical-state.py', 125155, '2fb6495a865d5f79948c8dfbee46ad5ffd18d47c95707b4be96890df1b3d4bbc', None), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None))
# DG18 prospective Windows resume source; historical profiles remain immutable.
SOURCE_PROFILES_V1['composite-20261029-dg18-native-resume-v1-core'] = (('claim-run.sh', 31259, '1c00c1707443886a2eff09785fa945b8361f34fd1ee84b082a1326428456c3a7', 420), ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', 420), ('claim-run-rotation.py', 259408, '969618c330cb4ae450af60431db9ab5e3a148610724e7fd674db10e2117103e8', 420), ('rotate-canonical-state.py', 127297, '8ea4b99162ebaf4f1338fbb9086b4da2fd58d94dea3cac6d82d64744520de631', 493), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493))
SOURCE_PROFILES_V1['composite-20261029-dg18-native-resume-v1-original14'] = (('claim-run.sh', 104155, '472b9f6493fa5a6c11a4ce24ca7f64176a98de6756d2ac0eca3b25397ab331e6', None), ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', None), ('claim-run-rotation.py', 246657, '82ddcbb3cf476098fbcac57c0550d4240457688df2c4504c8ab8caea2c3367b1', None), ('rotate-canonical-state.py', 127297, '8ea4b99162ebaf4f1338fbb9086b4da2fd58d94dea3cac6d82d64744520de631', None), ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None), ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None), ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None))
# Current issuer custody and post-CAS uncertainty fixes; old source domains are immutable.
SOURCE_PROFILES_V1['composite-20261104-dg17-dg18-custody-v1-core'] = (
    ('claim-run.sh', 31259, '2405210c86bb842fcd3a1304e83f2a14eceb4c9f06a5d16f40c8a8e4531d4e28', 420),
    ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', 420),
    ('claim-run-rotation.py', 259820, '2a35fc864297604be1839024fca899b3fb2becdb8d0f08377629b026d107051e', 420),
    ('rotate-canonical-state.py', 127297, '8ea4b99162ebaf4f1338fbb9086b4da2fd58d94dea3cac6d82d64744520de631', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
SOURCE_PROFILES_V1['composite-20261104-dg17-dg18-custody-v1-original14'] = (
    ('claim-run.sh', 104155, '83411f994564f7d5e87cbfe61ba093bf0bfc338ea6b55b1bf4fa561883b7bd2a', None),
    ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', None),
    ('claim-run-rotation.py', 247069, '60b96654209ffa21091ce0bdcda1135d73ff0c116750842277019a1b26787a4f', None),
    ('rotate-canonical-state.py', 127297, '8ea4b99162ebaf4f1338fbb9086b4da2fd58d94dea3cac6d82d64744520de631', None),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', None),
)
# R4 fixed native-canary/source integration; all earlier profiles retain their identities.
SOURCE_PROFILES_V1['composite-20261104-r4-native-canary-v4-core'] = (
    ('claim-run.sh', 31259, 'cade5a010143b131ac70758ef68d907c4238dc5a596f341cc1be108eb1a147a0', 420),
    ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', 420),
    ('claim-run-rotation.py', 264505, 'b599e7efbdac3008b5720f2b65796851eb163a2c287753d68abd232211c5d82a', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact R4 controller initialization successor; previous source profiles remain immutable.
SOURCE_PROFILES_V1['composite-20261104-r4-controller-initialization-v1-core'] = (
    ('claim-run.sh', 31280, 'ad0dac4014087970c4898bf574207a871b8e08929a605889e038fe4dfdec404d', 420),
    ('validate-run-root.sh', 114967, 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a', 420),
    ('claim-run-rotation.py', 288433, '5ccadac1f8576d647b26a8dcb95beda1de55fd9abba280410087f96310d01adc', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact R5 Windows path initialization successor; previous source profiles remain immutable.
SOURCE_PROFILES_V1['composite-20261105-r5-windows-initialization-v1-core'] = (
    ('claim-run.sh', 31280, '7320327b903714358647bdee550bd795e087cc83db3b756e804264ad5bbf7be3', 420),
    ('validate-run-root.sh', 114967, 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a', 420),
    ('claim-run-rotation.py', 288439, 'ce40c4410011e46b209df718207b58c15d18e60db1379e7b66b24f04616637f9', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact R5 Windows companion capture successor; previous source profiles remain immutable.
SOURCE_PROFILES_V1['composite-20261105-r5-windows-companion-capture-v1-core'] = (
    ('claim-run.sh', 32290, 'dce0e6af8ce69e63283d0ed5ad1496779d5f2c1b90024c79228af5e22df75d4c', 420),
    ('validate-run-root.sh', 114967, 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a', 420),
    ('claim-run-rotation.py', 288439, 'ce40c4410011e46b209df718207b58c15d18e60db1379e7b66b24f04616637f9', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact R5 Windows internal load-binding successor; historical source profiles remain immutable.
SOURCE_PROFILES_V1['composite-20261105-r5-windows-load-binding-v1-core'] = (
    ('claim-run.sh', 32290, '58b2d0a257f90fcf50a87e9b4f31789bdf2bea1574d75ff55bcef7f80fd8e1bc', 420),
    ('validate-run-root.sh', 114967, 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a', 420),
    ('claim-run-rotation.py', 289555, '5563f6a8ccbdfdfeea25b6370a4fc7a94ca44f424187b6527d6103a9e56ba8bc', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact H0 mechanical-template successor; all prior profiles are retained.
SOURCE_PROFILES_V1['composite-20261105-r5-h0-mechanical-template-v1-core'] = (
    ('claim-run.sh', 32290, '9bce5c887cd89c2d2991b84f1bf765787e7a6b75a2eba29a8433c3a6c05f73a3', 420),
    ('validate-run-root.sh', 114967, 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a', 420),
    ('claim-run-rotation.py', 291624, '128dfe66ce656cd194d5fe1e55b245fecb1b4fd811dea87f75f8ace4a59a0487', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact DG17 owner-timeout reason successor; every prior profile is retained unchanged.
SOURCE_PROFILES_V1['composite-20261111-dg17-owner-timeout-reason-v1-core'] = (
    ('claim-run.sh', 32290, '167a5c2570efbbfccd8aee506fde244118878c52ca0ae8c17af05bf22292e706', 420),
    ('validate-run-root.sh', 115445, '9b23638dcc3b9d13c7297068132c68fee8c553b8ab27aab214685f1be29e8ece', 420),
    ('claim-run-rotation.py', 291624, 'ad4afefacddefe7bb153ab12f0c68bf4ad919eb7794217aecec05730fba72630', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact DG17 yield scheduling and Windows owner-tree bound successor; every prior profile is retained unchanged.
SOURCE_PROFILES_V1['composite-20261112-dg17-yield-schedule-owner-tree-v1-core'] = (
    ('claim-run.sh', 32290, 'a58d27accd96b91c4fcd66efa9680360ca45394505b22572ea114541a1449728', 420),
    ('validate-run-root.sh', 121794, '06ba1dd6e516348b1248bae502361b1e610c06a19950b9cd03ecdcc25575b562', 420),
    ('claim-run-rotation.py', 291624, '860fb174149c7c35a18e7b1ceea6cef6eefef6f7f055e4235f8eeea0de9450e8', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact DG17 Windows job-completion successor; every prior profile is retained unchanged.
SOURCE_PROFILES_V1['composite-20261112-dg17-windows-job-completion-v1-core'] = (
    ('claim-run.sh', 32290, '5b8f88cbf8d9ab5c2d9c3f5647887578eb7fd52913c673c6eb947f41ce8cb196', 420),
    ('validate-run-root.sh', 122448, 'ee2bb6e5b49d56be8541816d3e906998b0083d8446d56c89667a7213a79acc13', 420),
    ('claim-run-rotation.py', 291624, '8da36303035cad030e01331ca1eafb0968137e0e42004e908e85d37cd8cffa2a', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Unowned Windows processes are refused before execution; prior profiles remain historical.
SOURCE_PROFILES_V1['composite-20261112-dg17-unowned-containment-v1-core'] = (
    ('claim-run.sh', 32290, '0a1966997827478a4aa017712be3b668b7896dc4fe97d6e8b7bc6e572e4277fb', 420),
    ('validate-run-root.sh', 122768, '9ffd7a2ae38ba9c1fea49738168b26c840856d88be5b80f4532562ca09981d20', 420),
    ('claim-run-rotation.py', 291624, '7523ed5fd31c498f0ef32cf1be5ea5c14f1ba969cc1e780cfe788d685995693a', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Owner temporary directories are removed after the owner; prior profiles remain historical.
SOURCE_PROFILES_V1['composite-20261114-dg17-owner-temporary-v1-core'] = (
    ('claim-run.sh', 32290, '0815c06589f657a2ae467f7ebc1d106e6f0cc425f4b99ee4edce6b38ce5db353', 420),
    ('validate-run-root.sh', 123126, '7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad', 420),
    ('claim-run-rotation.py', 291624, '866e9f669625fe3df29a3b3f4ff58f32d77a8a4b905ff8d6bffc9ef34561e42d', 420),
    ('rotate-canonical-state.py', 129890, '7112fdbe9722754cb6ece6f102b06533d3c3c89902f23ade53a7477b5a276678', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27208, 'c2868db4f385029ed75bd528d00026cb417d96c30fee6bb2bf5669c7c1128be8', 493),
)
# Exact current native owner bytes; historical source domains remain unchanged.
SOURCE_PROFILES_V1['composite-20261120-native-owner-profile-v1-core'] = (
    ('claim-run.sh', 32290, 'd8cff91ec4ba64a6cec43922f359c40c96539d1e1d2544f796814d0441c12b71', 420),
    ('validate-run-root.sh', 123126, '7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad', 420),
    ('claim-run-rotation.py', 291693, '9eebc5d5e57b47b0e4b4a2a846de1c0b55407713e14008a6de4d01e7a8c5e19e', 420),
    ('rotate-canonical-state.py', 129959, '86a9a2a8501aea60f1e333c421e25b19d4e9758a121296fedfa881185de0a5fd', 493),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Exact peer overlay with the current shared reader; prior original14 rows stay frozen.
SOURCE_PROFILES_V1['composite-20261120-native-owner-profile-v1-original14'] = (
    ('claim-run.sh', 104155, '83411f994564f7d5e87cbfe61ba093bf0bfc338ea6b55b1bf4fa561883b7bd2a', None),
    ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', None),
    ('claim-run-rotation.py', 247069, '60b96654209ffa21091ce0bdcda1135d73ff0c116750842277019a1b26787a4f', None),
    ('rotate-canonical-state.py', 127297, '8ea4b99162ebaf4f1338fbb9086b4da2fd58d94dea3cac6d82d64744520de631', None),
    ('canonical_hot_projection.py', 93893, '10f852a7b5741b4798824a06ae8933e6a5845b0541765470f3849455bddfba2f', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', None),
)
# Prospective DG18 A5 core source at 6424abcaf8ebb5034505dea1b91c28b865878332.
SOURCE_PROFILES_V1['composite-20261123-dg18-a5-v1-core'] = (
    ('claim-run.sh', 32290, '8ef82acf854b48bb2491eda99fc7a6015217d1b746f76e10ca45f29885aba7ac', 420),
    ('validate-run-root.sh', 123126, '7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad', 420),
    ('claim-run-rotation.py', 291693, 'f025447ecb28e288b1cb47168154e0c118bfc33feaff9a223372f706614f6138', 420),
    ('rotate-canonical-state.py', 129959, '03af87326e69974d1a321feb05ebac127598522fc705e61796efbb8630cdf07c', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27916, 'dc95d31e4a1fabb922013fe4b1da051ba5ec6194f12a5ca0eb02a6eef1637d76', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Exact prospective N07 validator and initializer on the DG18 A5 core.
_N07_PREDECESSOR_PROFILE = SOURCE_PROFILES_V1['composite-20261123-dg18-a5-v1-core']
SOURCE_PROFILES_V1['composite-20261123-dg17-n07-v1-core'] = (
    ('claim-run.sh', 32290, '084767d3b92877f4975abaae4cdad63c2a4ed78032253f8183910a850b7c87cb', 420),
    ('validate-run-root.sh', 124442, '94f37bf2b237f75b09d92ae7570ad895500c8f1c82723b076629937e82395a7f', 420),
    ('claim-run-rotation.py', 291693, '26012fb8274517810092a136532c1662c17e8add74757b65e6266478b0aae0a5', 420),
    *_N07_PREDECESSOR_PROFILE[3:],
)
# Exact prospective Current-phase validator and initializer after the N07 core.
SOURCE_PROFILES_V1['composite-20261123-dg17-current-phase-v1-core'] = (
    ('claim-run.sh', 32290, 'b3784da915d4b24e8610705a9cf4941a85f10bb32aa1b7e238537619a61a71d6', 420),
    ('validate-run-root.sh', 125279, '360dd2014a4d7050ea21b122bb45401a00b657d7db3a2d33117c5f7a9048846d', 420),
    ('claim-run-rotation.py', 291693, '794917bac03af26275f34733fc3f3ccc9df6771b839df126e5b66c06983586fe', 420),
    *_N07_PREDECESSOR_PROFILE[3:],
)
# Exact prospective shared-successor validator and initializer (ca06d866).
SOURCE_PROFILES_V1['composite-20261123-dg17-shared-successor-v1-core'] = (
    ('claim-run.sh', 32290, 'b059b6d903b9852053d7db6d3dbc23992440091dc43b4847468b6acc5208f784', 420),
    ('validate-run-root.sh', 125040, 'd6b3c0b268c4b2c0f40f2b718e23a1abf483d79ae8667eb8723b2e3c4b9b781f', 420),
    ('claim-run-rotation.py', 291693, 'd89e81193028b310b8a28f0cd2378829f0100a876bf56c75fcd0702aa727907d', 420),
    *_N07_PREDECESSOR_PROFILE[3:],
)
# Exact native-runtime peer overlay over the DG18 A5 hot projection.
SOURCE_PROFILES_V1['composite-20261123-dg18-a5-v1-original14'] = (
    ('claim-run.sh', 104155, '83411f994564f7d5e87cbfe61ba093bf0bfc338ea6b55b1bf4fa561883b7bd2a', None),
    ('validate-run-root.sh', 114674, 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978', None),
    ('claim-run-rotation.py', 247069, '60b96654209ffa21091ce0bdcda1135d73ff0c116750842277019a1b26787a4f', None),
    ('rotate-canonical-state.py', 127297, '8ea4b99162ebaf4f1338fbb9086b4da2fd58d94dea3cac6d82d64744520de631', None),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', None),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', None),
    ('canonical_rotation_inputs.py', 27154, '96aefca5859a974ebbccfd9a6d8bac80b472017366ba45aee07d4c0f36099489', None),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', None),
)
# Exact prospective DG18 OR core joined at 8d2a2918 (claim-run.sh, validate-run-root.sh, claim-run-rotation.py, rotate-canonical-state.py, canonical_rotation_inputs.py changed).
SOURCE_PROFILES_V1['composite-20261123-dg18-or-v1-core'] = (
    ('claim-run.sh', 32290, '0db7bc898cd39d005231655d4d3ca9b07731b4d3f6b9b752e2050d30185aa013', 420),
    ('validate-run-root.sh', 126814, 'abfb621b9683d1e361a662ed43a21cf8841fc9e6496029ea10eb5fa1ad8c9489', 420),
    ('claim-run-rotation.py', 292218, '8080adc3a2e4c2a659592844e36646f1f9b190c6b0e0dc7d4568463aaac1d759', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Exact prospective T14 initializer and validator joined at 09cef7dd (claim-run.sh, validate-run-root.sh, claim-run-rotation.py changed).
SOURCE_PROFILES_V1['composite-20261124-dg17-t14-v1-core'] = (
    ('claim-run.sh', 32290, '81738e54b7475bb68ac6084e4200d194f5e7118e580c1aeab6a26820d29eb237', 420),
    ('validate-run-root.sh', 126174, 'e5338b948554aef515f2373950594702cd527c5d9360b0d2589409e7bc9e77e3', 420),
    ('claim-run-rotation.py', 292218, '09882124335860c69fc58d352f9b0cfd67b49b9c2eca9bbaca79a1f6e07d55a9', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Exact prospective 5S initializer and validator joined at d298e64c (claim-run.sh, validate-run-root.sh, claim-run-rotation.py changed).
SOURCE_PROFILES_V1['composite-20261124-dg17-5s-v1-core'] = (
    ('claim-run.sh', 32290, 'dfcb8f4aa56552494da8d1c2fc144dadaba6703b4b7d0f211085c6c4ba4b5050', 420),
    ('validate-run-root.sh', 126682, '9ff4ffb1503c4f12642ad5d87be15aefc70b07a09330aff64a93cd27ab1413b8', 420),
    ('claim-run-rotation.py', 292218, 'd3b43697bdae0e55d63e8cd6140212584b27e9f65d09817737ea6e1ee42dfc1b', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Exact prospective OR-rotation initializer and validator joined at a84b5b6c+8f59b2c8 pair (claim-run.sh, claim-run-rotation.py changed).
SOURCE_PROFILES_V1['composite-20261125-dg18-or-rotation-v1-core'] = (
    ('claim-run.sh', 32290, 'c059ad1b409d57cd878c0746820f533c85a22fe41fb218db63aadfff1101c26b', 420),
    ('validate-run-root.sh', 126682, '9ff4ffb1503c4f12642ad5d87be15aefc70b07a09330aff64a93cd27ab1413b8', 420),
    ('claim-run-rotation.py', 292218, '824194feede2aa59ee6246c4845860d99d1382a202709058ec4017e3566baa26', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Exact composed core with the restored strict claim validator tail.
SOURCE_PROFILES_V1['composite-20261130-closure-f-w-full-v1-core'] = (
    ('claim-run.sh', 32290, '448d05275ed37eda28ca93df0cee8aeed9c0ad466504441fee20aea0e06834d4', 420),
    ('validate-run-root.sh', 126687, '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961', 420),
    ('claim-run-rotation.py', 292218, 'd7595f6f6c8f8fdad76c202b188c68ed8ccba60d49fb3ab8085650de629150f7', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# DG18 current-window clock refusal; all earlier source domains remain unchanged.
SOURCE_PROFILES_V1['composite-20261203-dg18-window-clock-v1-core'] = (
    ('claim-run.sh', 32290, '19e789f945adfabe84eb4799b27dac25610dfaaa931103d4e8479bf8922dc0e0', 420),
    ('validate-run-root.sh', 126687, '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961', 420),
    ('claim-run-rotation.py', 292295, '71e4655f3cf3dc9485c737f6a4ddc120b3596c10bb49b91e957b064b6d2d451c', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
SOURCE_PROFILES_V1['composite-20261204-dg18-principal-v1-core'] = (
    ('claim-run.sh', 32390, '7163568a8808dee80532375c7e2731df6593a720c75b24d8cf1866357324b451', 420),
    ('validate-run-root.sh', 126687, '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961', 420),
    ('claim-run-rotation.py', 315316, 'fdc578a8cf4df6e44d84d46c966c1324e7f0a134957b5dd173013b679ec95f31', 420),
    ('rotate-canonical-state.py', 132567, '335d0411e983cf3b2274015d1f7f1164cb26dc2a90ec4d231eabdc73973a234a', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420),
    ('read-canonical-pair.py', 31646, 'd98accc46e5894b613162ff724752969c368785d02f949dd4a518b4075a38c46', 493),
)
SOURCE_PROFILES_V1['composite-20261204-dg18-named-v1-core'] = (
    ('claim-run.sh', 32390, '2b5c5d39c0af34ff628c440017c26d9538ec984ae91d739b4f48c8c8a8e1da7c', 420),
    ('validate-run-root.sh', 126687, '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961', 420),
    ('claim-run-rotation.py', 315316, 'daa173b8ab5337f66975cd06133f9cbe7f5f60091244b1be6bc06889d29bf69b', 420),
    ('rotate-canonical-state.py', 132567, '335d0411e983cf3b2274015d1f7f1164cb26dc2a90ec4d231eabdc73973a234a', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420),
    ('read-canonical-pair.py', 31646, 'd98accc46e5894b613162ff724752969c368785d02f949dd4a518b4075a38c46', 493),
)
# Exact current source only; all earlier source domains remain unchanged.
SOURCE_PROFILES_V1['composite-20261205-dg18-open-verified-v1-core'] = (
    ('claim-run.sh', 32390, 'c75d982ad3b387b46b791eea88250a018a224eb8ef3c41ec5aca8c1aa24d8ed9', 420),
    ('validate-run-root.sh', 126687, '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961', 420),
    ('claim-run-rotation.py', 315316, '399f58c6790c4783302edee82730df2a4a0f7185187ccebdfbb78e2734a16875', 420),
    ('rotate-canonical-state.py', 132567, '335d0411e983cf3b2274015d1f7f1164cb26dc2a90ec4d231eabdc73973a234a', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420),
    ('read-canonical-pair.py', 31646, 'd98accc46e5894b613162ff724752969c368785d02f949dd4a518b4075a38c46', 493),
)
# Exact scoped-Git claim successor; every prior source domain remains frozen.
SOURCE_PROFILES_V1['composite-20261206-dg18-claim-scope-v1-core'] = (
    ('claim-run.sh', 32390, '2dae2799ca232c5149f7f57b317c27e63bb2122ce814a0922601c499ee587da7', 420),
    ('validate-run-root.sh', 126687, '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961', 420),
    ('claim-run-rotation.py', 315329, 'd51e6b3edbb1b18fc22f01cacc6e4a5036be66f6b65daf5e212e0f1bf8026005', 420),
    ('rotate-canonical-state.py', 132567, '335d0411e983cf3b2274015d1f7f1164cb26dc2a90ec4d231eabdc73973a234a', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420),
    ('read-canonical-pair.py', 31646, 'd98accc46e5894b613162ff724752969c368785d02f949dd4a518b4075a38c46', 493),
)
# Exact R0007 authoritative recurrence-input consumer; no native admission.
SOURCE_PROFILES_V1['composite-20261206-r0007-recurrence-input-v1-core'] = (
    ('claim-run.sh', 32290, '2476aa5f4d1883533fa3a8a93c923e8a3f9397fb6187c51f87565bb36ea19d96', 420),
    ('validate-run-root.sh', 126764, '11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f', 420),
    ('claim-run-rotation.py', 292218, '2cf89edde814d58e4d37b6c2c44c7e3e7334f0d4b0fd182095b77789f3e45d19', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)

# Commission03 selected-STATE/declared-evidence binding; prior domains retained.
SOURCE_PROFILES_V1['composite-20261208-commission03-closure-binding-v1-core'] = (
    ('claim-run.sh', 32290, 'bd4e6a9c5f2eda56e970406de1cf8afadd54e1604fa486aeef749783d3084042', 420),
    ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420),
    ('claim-run-rotation.py', 292218, '04185eafee254da62cf4372b2d29420ec2dfa29374c5301ef6dd4c49031442fd', 420),
    ('rotate-canonical-state.py', 127141, '008d63f41e647c85fa0b2d7ce3d8ceb02e5d4a587dd5a6213969446fb62a9a08', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420),
    ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493),
)
# Merged DG18 claim-scope and R0007 recurrence-input core; both lineages stay frozen.
SOURCE_PROFILES_V1['composite-20261207-dg18-r0007-combined-v1-core'] = (
    ('claim-run.sh', 32390, 'abcce86fe0da887df3b478139539154806390e78505a316e9e714cdabaa27a4c', 420),
    ('validate-run-root.sh', 126764, '11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f', 420),
    ('claim-run-rotation.py', 315329, 'c8006fc81ff451bcccf2c13a0491428753aaf57edbe6a285ef7aea97a93d7550', 420),
    ('rotate-canonical-state.py', 132567, '335d0411e983cf3b2274015d1f7f1164cb26dc2a90ec4d231eabdc73973a234a', 493),
    ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420),
    ('read-canonical-pair.py', 31646, 'd98accc46e5894b613162ff724752969c368785d02f949dd4a518b4075a38c46', 493),
)
# Exact bounded DG18 typed-admission successor; prior profiles remain frozen.
SOURCE_PROFILES_V1['dg18-typed-admission-20261207'] = (
    ('claim-run.sh', 32560, 'c723680ac06641c443510cabcf2513ebd68f01714bb289fab66339c9c6041588', 420),
    ('validate-run-root.sh', 126764, '11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f', 420),
    ('claim-run-rotation.py', 365973, '3a8b94f34fc83fe6a50fc85ce90f8f0ebd791075353fb1b796e145f97bd263af', 420),
    ('rotate-canonical-state.py', 139689, '342065928aca9a091aedaf117eb98e41e557ef7006a0b31dbaa5bf53e867abc6', 493),
    ('canonical_hot_projection.py', 100496, 'cb5ba61e0c9d23cecb5b88d9cdd54a05c88b29b5749793ffb687352e315f8b13', 493),
    ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493),
    ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420),
    ('read-canonical-pair.py', 32613, '15118fd267b7f6e09533e59a210509fdecc2f9f9fed903fabc66fcc494422262', 493),
)
# Exact complementary current source; retained profiles are unchanged.
SOURCE_PROFILES_V1['dg18-complementary-adopted-v1'] = (('claim-run.sh', 31252, 'e420b47fd4a377b48177227531ef8d81d465194cae024efa7496817becb479ab', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 403301, '899369d4510b163b3b3d8d45ebdd750101ba7ecebe9793cce79f748ac411eec4', 420), ('rotate-canonical-state.py', 179259, '34a665ceaa3984b19946caaafae82eda67987eb6f75c69d0ad093f3da300105d', 493), ('canonical_hot_projection.py', 144697, '0eca9d1d9e857c2a564fb49c5ed03788e624abb2fbdad19e28246c6e8c2c1b86', 493), ('canonical_custody.py', 40297, 'd79a56bfaa5feccae916e1c4c061e5f379f222ff09acf81be3c52497ac4babe3', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('read-canonical-pair.py', 33954, '0b7f541fe8950cff7706a9fa7082fe5177700c5a92d8d5d4a019107dbcbbbedb', 493))
SOURCE_PROFILES_V1['dg18-native-compatibility-v1'] = (('claim-run.sh', 31252, 'ed73a5ecce6ecf7083580e369f320c1306e496df3ef1375165380a7c2252b7c3', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 405102, '7b17ec56a4471b95a57a1c3f0fb4e746dd1c8e00a1bd850263c6cd6abffceb8a', 420), ('rotate-canonical-state.py', 179259, '34a665ceaa3984b19946caaafae82eda67987eb6f75c69d0ad093f3da300105d', 493), ('canonical_hot_projection.py', 144697, '0eca9d1d9e857c2a564fb49c5ed03788e624abb2fbdad19e28246c6e8c2c1b86', 493), ('canonical_custody.py', 40297, 'd79a56bfaa5feccae916e1c4c061e5f379f222ff09acf81be3c52497ac4babe3', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('read-canonical-pair.py', 33954, '0b7f541fe8950cff7706a9fa7082fe5177700c5a92d8d5d4a019107dbcbbbedb', 493))

SOURCE_PROFILES_V1['dg18-managed-named-final-integration-v1'] = (('claim-run.sh', 31252, '3ad89898aeb6b0254f685429d81a1403781cc5593808158e3a0b26ce228c50e3', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 405334, '913bbc2bfadac6aa566d8c1b055d7a57a720cd9584a3bf47bee77995598c35a8', 420), ('rotate-canonical-state.py', 191703, '2c83147afe58c274df9081534c2e9df92a48487013f73eabdd6663e420a95aa0', 493), ('canonical_hot_projection.py', 144711, '5e9835369f9f5ea45557654771c85bdd220616cae0ee0caf1f2db84f775e5a16', 493), ('canonical_custody.py', 43865, '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('read-canonical-pair.py', 33954, '4cd0a53d4a86789514046f12a528f9b6159bfe9afde8a3ff2f5c76eafca8143b', 493))

SOURCE_PROFILES_V1['dg18-realhost-0175-final-integration-v1'] = (('claim-run.sh', 31252, '4b5a36bb92bfd3159c25b27876ca2765cf83ffd10e9edc8618b24c27485f95cd', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 405334, 'c6bc4eefe896d6ee027c93d38fb53f15defd7b852ebe9244f1d5c53254e408dc', 420), ('rotate-canonical-state.py', 191703, '2c83147afe58c274df9081534c2e9df92a48487013f73eabdd6663e420a95aa0', 493), ('canonical_hot_projection.py', 144711, '5e9835369f9f5ea45557654771c85bdd220616cae0ee0caf1f2db84f775e5a16', 493), ('canonical_custody.py', 43865, '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('read-canonical-pair.py', 33954, '4cd0a53d4a86789514046f12a528f9b6159bfe9afde8a3ff2f5c76eafca8143b', 493))
SOURCE_PROFILES_V1['dg18-final-admission-final-integration-v1'] = (('claim-run.sh', 31252, '32800a014a1f0e7cb6cedca9be98fa9b75c7126e9b1cfa1fd2cd4e323854aedd', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 405537, 'f67699a5ad58d4fe1bfe94b4a9fa4ed91551b12b5bf504c83bb96343cfb85b41', 420), ('rotate-canonical-state.py', 198016, '3708e860033834f643b7e719536af43d43726da4621272a56e065a2f9c8f09c0', 493), ('canonical_hot_projection.py', 144711, '5e9835369f9f5ea45557654771c85bdd220616cae0ee0caf1f2db84f775e5a16', 493), ('canonical_custody.py', 43865, '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('read-canonical-pair.py', 33954, '4cd0a53d4a86789514046f12a528f9b6159bfe9afde8a3ff2f5c76eafca8143b', 493))
SOURCE_PROFILES_V1['dg18-ordinary-progress-final-integration-v1'] = (('claim-run.sh', 31524, 'ec0815ae344b4c7b636304b2a570c0e667605db1ab92d99d7e198f0411957d78', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 421479, '6895aa23e8407b9950e1e605d3404ae7794d42815091ce1ede458044370ad400', 420), ('rotate-canonical-state.py', 210978, 'a1f2341b84175206c7c53c42041da6d35186f1367f04f1f92352eccaf60e3472', 493), ('canonical_hot_projection.py', 152832, '2d8a6835e56d83a32f1c866a9418cf5c0b4f6b1594cee8632a3962afc185618f', 493), ('canonical_custody.py', 43865, '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('read-canonical-pair.py', 31958, 'e3ad048dfb6b128800edc62ba9cd8c41fa9d5fe1bd8d917f9fb82c6fc9f8be70', 493))
SOURCE_PROFILES_V1['dg18-typed-continuity-v1'] = (('claim-run.sh', 31615, '53805e3858931051f2ae68b7af1b81059eb5a8ad7eb006efa837734e773eaaed', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 421479, '6895aa23e8407b9950e1e605d3404ae7794d42815091ce1ede458044370ad400', 420), ('rotate-canonical-state.py', 210978, 'a1f2341b84175206c7c53c42041da6d35186f1367f04f1f92352eccaf60e3472', 493), ('canonical_hot_projection.py', 152832, '2d8a6835e56d83a32f1c866a9418cf5c0b4f6b1594cee8632a3962afc185618f', 493), ('canonical_custody.py', 43865, '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, 'e3ad048dfb6b128800edc62ba9cd8c41fa9d5fe1bd8d917f9fb82c6fc9f8be70', 493))
SOURCE_PROFILES_V1['dg18-selected-action-v1'] = (('claim-run.sh', 31615, '8618d823492b656c2341a0e4fe0e02c9b9666470b4434686836dcac9775424ea', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 420237, '706bee8a3ea02e6e50d785d5ae5c604038486fd8cc8c3eb2f6750dc0de8f8e3e', 420), ('rotate-canonical-state.py', 210978, 'cc2e7c73856537b6fc937af14f33ad3cb64d873b3f7d3ca59d69bcbb02aa56fb', 493), ('canonical_hot_projection.py', 153550, '0eb66a7fed96bfa8c7b313ed03f1f6ffef5f9337e178d2cf6e28fab647d318d1', 493), ('canonical_custody.py', 43865, '31df67211e0f0239093fc82473cfffe0cf43dae19971ab7c0171795aa01838e6', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '5af86013c884168016f8c5eba0a7c93a684109ef5a8685c61fac69517d1abdff', 493))
SOURCE_PROFILES_V1['dg18-serial-archive-v1'] = (('claim-run.sh', 31615, '2897479f1c2fa13f4bf157b8322c57efc6d868b0d4aed66130e4b4cf4827c6a5', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 415197, 'e48014c3d729b4712ecc6f0f8a6afecbcc93b4f9993c3e598242eb481beeeb7e', 420), ('rotate-canonical-state.py', 206922, '6fbca51802a7b85f124402c97c17b6103eb29736a88728261a63f65cb67f45be', 493), ('canonical_hot_projection.py', 153550, '0eb66a7fed96bfa8c7b313ed03f1f6ffef5f9337e178d2cf6e28fab647d318d1', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '0c5562583e2ba4ff4b998b2eb3cc6ff11989f890a7371cd3a98a1ad4377410ee', 493))
SOURCE_PROFILES_V1['dg18-receiving-v1'] = (('claim-run.sh', 31615, '591d3debe4d29d5bdb91eadbcf991e8f1e0c666bbcfa912fef7c6e1d90e8b4c9', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 413771, '1577670a76c7181e6560c1e09e7259b7e6b448d2c7554a50bad6d7d3132865b4', 420), ('rotate-canonical-state.py', 206922, '6fbca51802a7b85f124402c97c17b6103eb29736a88728261a63f65cb67f45be', 493), ('canonical_hot_projection.py', 153550, '0eb66a7fed96bfa8c7b313ed03f1f6ffef5f9337e178d2cf6e28fab647d318d1', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '0c5562583e2ba4ff4b998b2eb3cc6ff11989f890a7371cd3a98a1ad4377410ee', 493))
SOURCE_PROFILES_V1['dg18-lifecycle-v1'] = (('claim-run.sh', 30945, '148e277d2b01f50a9a14cd5d1a8997713feee8a36bfa6e89a83136482ab65aee', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 414766, '80e642baf8630e469bdabb5fee23c7ad4875ee06ec700c2b7d1ee3987424f7dd', 420), ('rotate-canonical-state.py', 206136, 'ff01f4ba80ec33515e718d7c29db55d062ffc3b609f72e9fc08fcf29ea956c3e', 493), ('canonical_hot_projection.py', 153550, '0eb66a7fed96bfa8c7b313ed03f1f6ffef5f9337e178d2cf6e28fab647d318d1', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '0c5562583e2ba4ff4b998b2eb3cc6ff11989f890a7371cd3a98a1ad4377410ee', 493))
SOURCE_PROFILES_V1['dg18-window-v2-projection-v1'] = (('claim-run.sh', 30945, 'ec128dc1a94172f2657d3c61ed05c0258f3aadcc7fde0734a110c9afbf2a053b', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 414766, '8f1fdf4bcf03eb007c5253c98d22566cf044bfce17943ec54916b3ddc425ec4e', 420), ('rotate-canonical-state.py', 206136, '71dc2db17be720a48e19ba4d65534cdb411d192280e2b59bde591c8509765757', 493), ('canonical_hot_projection.py', 154256, 'ac1679527ed21f464301b19242080b2d001d444526bcc70302734d7a7147282f', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '3c4fbc55c98dbf511bf0958e81087c00a7a3ef013383f579a9bd9f8ea9ab844f', 493))
SOURCE_PROFILES_V1['dg18-discharge-v1'] = (('claim-run.sh', 30945, 'dc18631867670168c16da77ca07ba4ea4160b45e8c584940636ff9ab5f566725', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 414766, '4c88b684316ca583d0060df64174c0f978022e74eab41e0c28ace5423e139dd1', 420), ('rotate-canonical-state.py', 206136, '285939f452565f3943e108f9fda559cf8dec0690063e177f4f675730d54f0e87', 493), ('canonical_hot_projection.py', 154422, '1529b7fee35672cc306c51af0b45214314d4d0cfb3202b9ced8943162fffcbcd', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '177da9fbf9b05b4fd789508a94ab593404b99452d79a0d9b826f933cc3bb36e7', 493))
SOURCE_PROFILES_V1['dg18-bracket-v1'] = (('claim-run.sh', 30945, '6ac599ea73e547163f8306176a4ac423da88fea409e3650fd34a26c4f289d24a', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 415894, '6a83ba999958b10d590f0e252fe055ebdd3fc4ea59598b6a3752f8a1d3c23dee', 420), ('rotate-canonical-state.py', 206084, '771876ce483ee55ae90aa90d5cc070dc9d80b77eb811d99bcb831246cdff3c1c', 493), ('canonical_hot_projection.py', 154496, '9e84a61f71f3fb2159009e5c338975018184b7e09278fcd039a383ecaee2448d', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '814ede31468357385c55a69d1ba52217629133acb79fcd120d0702f8ae70a31c', 493))
SOURCE_PROFILES_V1['dg18-counter-v1'] = (('claim-run.sh', 30945, 'f538adb528362504f2c8b535e3f5769df956ee833dfcfaa04355337e36579fec', 420), ('validate-run-root.sh', 129117, '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c', 420), ('claim-run-rotation.py', 416634, '2b8d06b116871313c80598a1ee8d9e58dba73e1d633e1b645531af217e923f16', 420), ('rotate-canonical-state.py', 208121, 'f77bfe0f28a2f58f0659d0e3e5ec7915a104127ee8b7df31ec8eafc7bfb47c02', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-review-binding-v1'] = (('claim-run.sh', 30945, '3f595d7051ebc368297d63ddc905ad4a0decdc6ca51585b3239dc2890a127a38', 420), ('validate-run-root.sh', 129291, '8f1725d7915176f47ae6c13a4b12ed241c5b0e02e2cbd7322a0b740ece28b28d', 420), ('claim-run-rotation.py', 416634, '2dc0739c2fed1e8bed1f6cc01e27663cf1ede6ee6a2a61f9e91fbcc15d56ab0e', 420), ('rotate-canonical-state.py', 208121, 'f77bfe0f28a2f58f0659d0e3e5ec7915a104127ee8b7df31ec8eafc7bfb47c02', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-retention-close-v1'] = (('claim-run.sh', 30945, '2c724b15eef45710a26e601cc4bf8f9402cbe0f89dda5da0dc8ae964d337e9c3', 420), ('validate-run-root.sh', 129291, '8f1725d7915176f47ae6c13a4b12ed241c5b0e02e2cbd7322a0b740ece28b28d', 420), ('claim-run-rotation.py', 416774, 'e08a92f3de6a23bd8f628d4002f8d35bad51290a3665b19d0da0ddc09a78f0b9', 420), ('rotate-canonical-state.py', 208121, 'f77bfe0f28a2f58f0659d0e3e5ec7915a104127ee8b7df31ec8eafc7bfb47c02', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-owner-heap-v1'] = (('claim-run.sh', 30945, 'ec8c129bdde1da80cb6b6dcb97b1466b89113a56da7d27b43405b1a1bb131897', 420), ('validate-run-root.sh', 129291, '8f1725d7915176f47ae6c13a4b12ed241c5b0e02e2cbd7322a0b740ece28b28d', 420), ('claim-run-rotation.py', 417027, '3bdeb19cd0744b176c72a5962fdcfd3df9b6b8212ad22c107dfb646bd60bb05d', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-recovery-fence-v1'] = (('claim-run.sh', 30945, '1bbb43f89960dfb8a813609e3c6d0defe5c1547996512024541af4081ba5be4f', 420), ('validate-run-root.sh', 129291, '8f1725d7915176f47ae6c13a4b12ed241c5b0e02e2cbd7322a0b740ece28b28d', 420), ('claim-run-rotation.py', 417250, '6b2cc31b1f0da11736244cec6fa537d9b895b2850f7a480b7326fdadcbb71d82', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-join-reuse-v1'] = (('claim-run.sh', 30945, 'fb4667690c936f50f0612263a83c0cf8fb6d0de19ae44b954ad6c1fe6031e3cf', 420), ('validate-run-root.sh', 129291, '8f1725d7915176f47ae6c13a4b12ed241c5b0e02e2cbd7322a0b740ece28b28d', 420), ('claim-run-rotation.py', 417109, '5b130040dc56a54e94a5fc6730ded5dc5febc112c5486f694dbb7845e5f1166b', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-evidence-v1'] = (('claim-run.sh', 30945, 'e9da64f12cd1ba9d87abd800178bab49687baaa792bc3b7771e4824f797d5ade', 420), ('validate-run-root.sh', 128928, '9ca807d1c0864623efddd75c2f59031b2626c0a525121d4407f11648487b6d4a', 420), ('claim-run-rotation.py', 417109, 'a30e9d28b3474e73282cd6d3d4a618f48dbecaab2e2ded6b475335070cba9784', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-fields-v1'] = (('claim-run.sh', 30945, '89242bbeed953f90f8cd58e1ff2b91914f1b44ba32c1af9bd898072a80566947', 420), ('validate-run-root.sh', 129506, '44aade64776c58d10802e0af54eaf51891d212ea7f8897e93ecb840784039706', 420), ('claim-run-rotation.py', 417109, 'dac9c73cf6fc0e648b90e032251df009f3775828f0e4d0049a5986180e405294', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-status-v1'] = (('claim-run.sh', 30945, '76db4a5812ad0107762209021ae13f2d65873e3b30adc012e5332e0139f019f8', 420), ('validate-run-root.sh', 129020, 'eb21748c334be46e2d73159813434a4af218490b582b9d99bce91efa657c0736', 420), ('claim-run-rotation.py', 417109, '516cb4345d5fbe1ab825d62819c5595970fcc2ef7632c5d6a8f502d5dd46d161', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-admission-v1'] = (('claim-run.sh', 30945, 'abddb85a981f6a0c29b531057f7b16fd382f5fbf33fb2e39b2aa7a755fff75b8', 420), ('validate-run-root.sh', 128991, 'cd597954cba1e8435361299912e56fd89dab34980b2f1d35f2451eb9da14fb9c', 420), ('claim-run-rotation.py', 417109, '37d834688e8e5218cd2259bde80a930a1d8add26fc7c18f12134a260744a50e3', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-outcome-v1'] = (('claim-run.sh', 30945, '44cfe08e1da8d5c624069b95a10533dc5c7fe76340ccf00db247cef49c118e90', 420), ('validate-run-root.sh', 126111, 'd0fbf603c8b7ee7c7c515063f50c074fb65c31d815b04124232c9404b6ad6b04', 420), ('claim-run-rotation.py', 417109, '09dcbdc93d059f9a62f7627f6e64178a99eb977a6dc136b5b03a1c689fcb29de', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-interval-v1'] = (('claim-run.sh', 30945, '3481ffce57dafdc96dfcd85b7d90f8c322e0ddbaa56328a94760a74b25c44bb5', 420), ('validate-run-root.sh', 125230, 'b91469abc90e732160dd56b60550414efc28476d736f8561a40fcf91252d83dd', 420), ('claim-run-rotation.py', 417109, '026dd93f57b92e07c3946e814badf1057a6667d13b8f517c2e33b814a0a50766', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-live-v1'] = (('claim-run.sh', 30945, '7c657f16f30b87f862b99c0f8c3c58daed1ad642e54ee0d3b451155a9122d6a4', 420), ('validate-run-root.sh', 123700, 'ceac4c314c1fd127d670f40a9a72907f1c2dfc56c3172c4847dd217d457caf0d', 420), ('claim-run-rotation.py', 417109, '21adabe6b9e9a129e9ec9afafb7162c5b74129fbda7880482ae010e115e49f54', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-physical-v1'] = (('claim-run.sh', 30945, '5dd94a2ea6cd5f62d4a606694ccdd7cf0167e9943d7973d5cb47daadead024c7', 420), ('validate-run-root.sh', 124602, '5421219691e7f5c54d94083dcb9edc1cca2c44ebeeb856092a466a2103eb3276', 420), ('claim-run-rotation.py', 417109, 'cd82de3d27f7e8e057a39b9c90d1f6d0f5500d4e1b8e006e378ff0cc589cb272', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-declaration-v1'] = (('claim-run.sh', 30945, '45a0d2a2884455b509e8229bbd98b75460729ee839f30b93dd4a3c32fea99460', 420), ('validate-run-root.sh', 124537, '0bbe158c8c7212bc7d58d7b39f4fc6969418af99260ce66b08e5d5b30075dcc2', 420), ('claim-run-rotation.py', 417109, '1c3cc99614fd72e1c12198385e8d70585e391adb77de6dfc89b4da785b6d5e87', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-boundary-v1'] = (('claim-run.sh', 31168, 'cd510578b9c024409f2400af583b9e3731ab0c11713d7e3a3dc40fca618f8397', 420), ('validate-run-root.sh', 125804, 'bc28929ba4f9ebec17c354b710b4011633912b18fbb2e227f350788c693262e9', 420), ('claim-run-rotation.py', 417657, 'e8770b3b828ed86174298bf8b1c1666458ae5f285942e96d490907596dacad11', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-receiving-v1'] = (('claim-run.sh', 31181, 'ce760557aa3a0b63de7e163fe0c614603882c78c2c29d4738cffb9daa2e48a79', 420), ('validate-run-root.sh', 125983, 'b8c903457b21a482b113e561531a05f082641ed0c7535f830b5edbe64d0bac38', 420), ('claim-run-rotation.py', 417720, '0cd98da3f936df0d19014938a63a1d0bf9f2199b0068baf192f4d50ad195d4b8', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-scope-v1'] = (('claim-run.sh', 31181, '804ad47be86966e99960d1704366b1f92e4dde20df8440098689749835d084f4', 420), ('validate-run-root.sh', 126111, 'ea38e69b3198cce70d12804231284ce8d5e3afa1e9865b5fc21b6145d1985b8d', 420), ('claim-run-rotation.py', 417720, '37551b4758853baf3e26d54e73de50daaaa990db09545d2027e113711072b5c0', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-selection-v1'] = (('claim-run.sh', 31181, '5983ce7b10614a69c0c9d3785694ec4d674b5ffd7581b50903f3fea1a5a1083e', 420), ('validate-run-root.sh', 126180, '00a425635d11aaefc7320937c5dd653526822abfd50abaafbaf8351f387f85a4', 420), ('claim-run-rotation.py', 417743, '9e1a9134381c6e00193ca0201c0ad4a2d70fe9c0b5a7f71137fa092c2c01cf46', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-membership-v1'] = (('claim-run.sh', 31181, 'd48f9447f5b97ef720c1febda294ea4638679f6c41668fdac15e9cf9251d4b52', 420), ('validate-run-root.sh', 124720, 'b244bb024dde263f894f75a3c54b9e345ab93fd19087e137d6f785a48e1e95b9', 420), ('claim-run-rotation.py', 418815, 'ffd75134297222fd1873d541df94d604da223f75c7af9b666c94607a7c58d608', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-selection-v1'] = (('claim-run.sh', 31181, '57c30c771ee4acd88e09be0f6314f1ec36d01db16fee934719b432e9a228f60a', 420), ('validate-run-root.sh', 127540, '965e039805e3f215beadddab3a8ffabfcd31ac55436b3d1c441919cdd416068a', 420), ('claim-run-rotation.py', 421768, 'e7412ad2d38c1419de320ae43b41483f4f5cf3bdae9d1e6ba7b6d4cc47aee278', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-epoch-scope-v1'] = (('claim-run.sh', 31181, '5217b63df4d3ccb4f76afab6880a1f15ee36d0ae8ee654d1c7276ae83635fd58', 420), ('validate-run-root.sh', 127540, '965e039805e3f215beadddab3a8ffabfcd31ac55436b3d1c441919cdd416068a', 420), ('claim-run-rotation.py', 421971, '76c414a1174437d9cacd44346e3c6d61286caef9c579c61689336920993e7153', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-discovery-v1'] = (('claim-run.sh', 31181, '572ee890bdb519353787d17395c1510275e3bc6e5218f3f3d4aadbf810abb59f', 420), ('validate-run-root.sh', 128263, '0cc6c562ba95f17ae1556aaf8299838e9521af567303ad5e7ef1f64cf01e1289', 420), ('claim-run-rotation.py', 422531, 'cd505c00d9dc3d8e0e082dde6c50a51e72a68e51dcb36d00e0bad323e987df74', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-observation-v1'] = (('claim-run.sh', 31181, '681c476a4772a1fff834ecee0a6944b99e6c2e0b811ea94c30ddc3a8202bbbd9', 420), ('validate-run-root.sh', 128344, '471bfdbf7325230f69412f3b1c5c872bb17bb40f7c2d2fae887d9f3d1b3d47fe', 420), ('claim-run-rotation.py', 422531, 'ddc4ee0b10a08f24af8bf4ef850a74b5bc1f00b9be4ee1a2badef9b71b1642b9', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-handoff-exclusive-v1'] = (('claim-run.sh', 31181, 'a270f85c1de2ce5b678febab69e88ad7b577406590e3ae600392fd747400314c', 420), ('validate-run-root.sh', 128513, '85c176a5c56e68a38f5699cb7e7cf9192ed2be364d0e4e1aa8f127b3e37eb8b1', 420), ('claim-run-rotation.py', 422531, 'a53e03141feb1ccfd7b4b9e612ef85ff6143f0dcc335b6ca4b1a051f71fe234d', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-fence-boundary-v1'] = (('claim-run.sh', 31181, '64074d8eca0dc4c61436e6d308074dc5d2ef6f2deb90a9102d8239b754cb3987', 420), ('validate-run-root.sh', 141234, '8ecbda2c66c8ab7f1e0f378e0ef91654a20736aa4e8d36b391d990b14dedb700', 420), ('claim-run-rotation.py', 422531, 'ec884c1d49a1513ba1d597074220fcc62627fb1136718e6f97c24f90bf7dbcc2', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-capture-bank-v1'] = (('claim-run.sh', 31181, 'b458c263fb3422cba2790eb6365a10bcfa007c65ad35810a832054338e583d9a', 420), ('validate-run-root.sh', 141549, 'a09b1a2824a95d70347f76ce4825f3195d3eae0fbc02e118dcc2a3249687812e', 420), ('claim-run-rotation.py', 422531, 'd162c63398eb73342963a71645b65e18566c9df043871f24431325a0bea2df36', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-stream-identity-v1'] = (('claim-run.sh', 31181, 'af894ec3ff38126089b9e02154694b2a13fa14d371bee18aaf00969127ae12d2', 420), ('validate-run-root.sh', 142312, '23a044934097f51862725d2613a916f9bf52f69b734ddd0ba799e4445ff1b21b', 420), ('claim-run-rotation.py', 422531, 'd43c0d1b30b8802bf4bb14ec8fba484b3fef026bf22e06f24ffd975912364410', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-declaration-syntax-v1'] = (('claim-run.sh', 31181, '599e6f229d225761787ab9f39ab549e039e57f60d4b2de47f6827d81f95f26c9', 420), ('validate-run-root.sh', 148550, 'e35122597b7bc5526ffb74aa52dbde1be19261ff0e05b9ee0667ca106eece1f5', 420), ('claim-run-rotation.py', 422531, '61a83824a6e7bcb87adc9406485188fa647f2afef98d1199b2186c188b4538d8', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-comment-boundary-v1'] = (('claim-run.sh', 31181, '79ba2d6fb22f7d82d7ab74eee88cecbf8284ba3b0c66c3e54556feabe4bc3849', 420), ('validate-run-root.sh', 148604, '07c49dd32fd20b005a7414438cc489530c2a6da19e071fe28f83483bcbdd3c9e', 420), ('claim-run-rotation.py', 422531, 'bf1090cd216b7baeab459418acfef657a3ff2f64e77615ea7c83d83c36f4c4b0', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-expansion-extent-v1'] = (('claim-run.sh', 31181, 'c102466667c32a813de49ce210400a6dcdfc404189ec3986afd9d69f9ed7c592', 420), ('validate-run-root.sh', 148967, 'c2b6aee7615c70359cb0ef88d6312445af360e81ebf7aebd54f753e5158ec644', 420), ('claim-run-rotation.py', 422531, '734bea68e356a29e7ca4023c9c3a4ae4b05084d0ecb4fe7e8fea0e89b5c6965f', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-invocation-roles-v1'] = (('claim-run.sh', 31181, 'c91cb1743dd1bb71dec0f1a24af18d81b9507788a7bfcd98131eb063a70034fd', 420), ('validate-run-root.sh', 154212, '8bc20f500599dbf8d19332e3a8678397b544a15d0522f7471ce3b10059852b2e', 420), ('claim-run-rotation.py', 422531, '6442d25800cf5a20c6200fdb9412b3455c6cf3d5e8b6826a493f222267b3c92e', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-writer-effects-v1'] = (('claim-run.sh', 31181, 'e402d4034573f71f876aa82c991fa69f44a5c93ad8b47b3a4d94f6a097d352de', 420), ('validate-run-root.sh', 157070, 'b7b63956b23f3caf520d6edc21a22a9847c70575358bc1652c31112b10ef8fc6', 420), ('claim-run-rotation.py', 422531, 'e60669808da2a654029381f8fdd9326c9b83ad70bc7a5df7282db27ab09295d1', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-field-ownership-v1'] = (('claim-run.sh', 31181, '0b5757041c45a158feeca9a1a645d8b94d43ca567755a21bf40a6d98d0382d9c', 420), ('validate-run-root.sh', 161352, '724ea7517349029a6cf08a5e962911bbb572b2e953564784ef7e2e3dacc3e71d', 420), ('claim-run-rotation.py', 422531, 'd408192da5d83f3275c4de764e57a5bfd30b5e0dc17fea1140c83e6588b0493a', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-positive-domain-v1'] = (('claim-run.sh', 31181, '76f97d5aac253834422ad28087d6b6c6bf298bb716276bb3e984bd3f6475d528', 420), ('validate-run-root.sh', 166239, 'a616e382f0d9ee4dbec1745ba458e05a53d6a3e50b6d502fd10c5f9329038cc9', 420), ('claim-run-rotation.py', 422531, 'a6b633b7a5e0912c7a6e4b5837281f002974ac905bd1b7fcc354448e22ef3678', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-stage-reading-v1'] = (('claim-run.sh', 31181, '4e40ea17c793bec3c2fcce15fb6ba6cfb6e2d37dfd67785670a72481d6e62a17', 420), ('validate-run-root.sh', 171915, '77c7d8b907aea841c9f5b3f2beab5ee1dc9bf638fe66e28c448939c3b831f445', 420), ('claim-run-rotation.py', 422531, 'ea12894fee3f1860355561fb9b4940a25b24de4428d26c60f8ae73c6b626e657', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-quote-wrapper-v1'] = (('claim-run.sh', 31181, '88c476c59ff04a61c7c25bc373549fb5828982d848f723d80d9e2a8354445c42', 420), ('validate-run-root.sh', 177965, 'aeb7e6d7b40a37f54095bdbb2cefffe80cf489e4c821566e0aa82dbd701cc168', 420), ('claim-run-rotation.py', 422531, 'd3ccce1d28fa672019c0090b2c593dc03b1bb7ea30d217ec3866fcd2b07d5a1c', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-alias-boundary-v1'] = (('claim-run.sh', 31181, 'c44cc47394a4af17f14f6b87365f2a69d076cc036fbee32c6c5bf60ecc636e3b', 420), ('validate-run-root.sh', 178616, '4d8472c057e0e3906941baa0c44f4995e2e31724d48ab152c321a2c5a82e3e0d', 420), ('claim-run-rotation.py', 422531, '5a915f1f2092a7cb70b09d75f98bcec3bbc4bb655ab12131e064aa17da105a84', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-apostrophe-alias-v1'] = (('claim-run.sh', 31181, 'dc59b08fac275dfd762c9dcda7833d2126dea31a6ccfc54e54a86142a797c6b7', 420), ('validate-run-root.sh', 181218, 'ebcaa41b5453970a04b5ad9ff5c9d2852c325973d11a1e2fb399b7d2a888662b', 420), ('claim-run-rotation.py', 422531, '47d6d340993c7f2ec2d796b81b25ecf44f01c1fbeb619638d28c60876247182f', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-scalar-producer-v1'] = (('claim-run.sh', 31181, '37911e809484b4fb1dcaeadbd6d78505eec060b9c8c1a390488c7e98de81082d', 420), ('validate-run-root.sh', 181359, '6c52ca926b8f37ed0452ee9523f026fed38f90cab821ce0a5320eb63459150ed', 420), ('claim-run-rotation.py', 422531, '34eab16deabe61bff5b1c41bcd6b571adaadaeee6c884480e35212b1c6cd14ef', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-battery-corrective-v1'] = (('claim-run.sh', 31181, '643a2899126b03727e1a140df6224a17a5bb90c2f2e47cd5932230574e6aff90', 420), ('validate-run-root.sh', 181629, 'bfedbab34e168593840d6a25436385ad15f5663334d916bd05619c22effde0cb', 420), ('claim-run-rotation.py', 422531, 'f56e13dfbd80744d6068b2ab0ca218ce039cf43e865fbda73a9b6957f7ccf222', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-custody-v1'] = (('claim-run.sh', 31181, '9d2ac6a5bc043ab1cca65fc472bd7c30e95ba5220612c277ad8dcc4d6f777e39', 420), ('validate-run-root.sh', 181928, '72ed1cebc5657a4b57ecbae8986710f1bb593e5789b45c310526a5b6fe7b1189', 420), ('claim-run-rotation.py', 422531, '5bc079dccaae74a3b08745c896156d0a970fe3a1216374f5a895f1e9445b2af7', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-bank-discovery-v1'] = (('claim-run.sh', 31181, 'fcf79a960ccd57b87bcd36d0c6ab72be4270c238bf225b5cad44e58c9ce5b376', 420), ('validate-run-root.sh', 182933, 'c6d57176f6b586588ffb2b5e8583913f75371f078999e58bab9a68aceae04256', 420), ('claim-run-rotation.py', 422531, 'f36154e2119fd0239cebaedf6670938e013ec9d7196b2b5be58aa1364707d717', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-retained-identity-v1'] = (('claim-run.sh', 31181, '1c4e3b31a2d3d62035660ea131be7757511fd51b85f3fa5db9eb2677036e7a55', 420), ('validate-run-root.sh', 184418, '6040a7dd917c1b61767e458a0e48364cce7dac04221aac6c8a5667e42d13eb46', 420), ('claim-run-rotation.py', 423299, '79978d005995d7da7025ff2880179b22753f4d155a77e7a92c81385e6ca07ab7', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-physical-member-v1'] = (('claim-run.sh', 31181, '49bb8cfa88e1583fee18682a53c1d96408a455f2c2d62bbec850c25a4911273d', 420), ('validate-run-root.sh', 186474, 'd086df894c9af7b514f06880210e7a410cc77fc350e0e948f3040c8dd9739c51', 420), ('claim-run-rotation.py', 423578, '492883fc7f8e130befdc55d5041d5adfe4da21b60ee1e331a489a143c786b8f8', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-live-phase-v1'] = (('claim-run.sh', 31181, 'd7b88ef944002377e556abcc7efe09539d772fa0030453840aed176864d901f8', 420), ('validate-run-root.sh', 187701, '4b4d0a2ed6f78c37a8436b47c8ea669ebc0d3f92ddd410248441022d6678f12b', 420), ('claim-run-rotation.py', 424415, '79606870c9790ba920332a49c2e97b6b245d9188349684e0f33eb2e95daa6d4b', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-selector-scope-v1'] = (('claim-run.sh', 31181, '6b6fd81401f0113183abe06366af2aa92d7ba29b5eee6c325777b24e41714562', 420), ('validate-run-root.sh', 190067, 'ddbcc1dffc5e3cf853d359222f987e796549213234ba6fd7858e8de6a5c696cc', 420), ('claim-run-rotation.py', 424744, '7b0c67a81f5d1a4bb948ca21eb12393a638aa27add153fb65a75ee2afc5a2761', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-phase-record-v1'] = (('claim-run.sh', 31181, '5a0e0914b352c1b533fa24f31ba58c0bd31d42693d67e724ce382ec0935dbaea', 420), ('validate-run-root.sh', 191119, '89a1975c501b408e7751f4cf45f1c68f7ed603252ae292d39d653aa7fc0252b2', 420), ('claim-run-rotation.py', 424757, '7a72c3dc225618a903baa99270d87aaa7b12a5b3040aa62ce9b47ffb1556bed4', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-andon-layout-v1'] = (('claim-run.sh', 31181, '8a71fac8914bc69b5f7b8a1b5e5e5287fe77f65fcf36b40e75696e5eb5d11897', 420), ('validate-run-root.sh', 192616, '98c7781e561e148c57657701291e18540bda5a699d3c63d5d28589af3a4e5f39', 420), ('claim-run-rotation.py', 424757, '9476e941b02d6f5e0978a57523bdd8b0acdfb5523ec4e9dad0fd59747205e096', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-live-line-v1'] = (('claim-run.sh', 31181, '61653e41160dd107793221094bf4ab9711bf9b6e4da46e3e2b80c6eeecd428fb', 420), ('validate-run-root.sh', 193340, 'c8582a1c382aff69927dea8cfd028b2e627113c57b85b42533c8b3dcd4075d4f', 420), ('claim-run-rotation.py', 424757, '2fd6fe4a9c9c7f0916e9ea8832fe3cc8d53b52f809cfea6525e321a2c2ea624d', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-binding-v1'] = (('claim-run.sh', 31181, '79e0293cbc9dab9d849401612c17697e3d0f039ca060f14c7989c000c59afbbb', 420), ('validate-run-root.sh', 195262, '52fbf36051d9caecd5fc175b6e80798698a42e80e11a426da93b1da6781c2019', 420), ('claim-run-rotation.py', 424757, 'c4bd7b920523890870f28092f88f89a16651106e44e16cee632b416e052e7883', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-owner-v1'] = (('claim-run.sh', 31181, '93a1d49c023099503ca6e1067b0291da279967f330c05c86c2302e7ed22775f2', 420), ('validate-run-root.sh', 196228, '8e5e77d9d888943b760307419bd26c71df00924f8b28976781db386ac4a92d17', 420), ('claim-run-rotation.py', 424757, '97e3a07bd6ef21e84a657218c3368b9fb8a7957cc79b238ec5d794ca73dfe000', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-lesson-proof-v1'] = (('claim-run.sh', 31181, '9e6b05c0265d642a38df194a8ab48c9214ba30a69460ea53ea88af31137424f2', 420), ('validate-run-root.sh', 197169, '216bf8f8ad0caabce4d42162635cbdf3f5bcdea70638d2c94384f7dea9c160aa', 420), ('claim-run-rotation.py', 424757, 'f33f712b86089cada01caa9f6bd305095cd3cbe240eda1b75d26c6b55b4d744c', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-chain-scope-v1'] = (('claim-run.sh', 31181, '8ae46dbb6955c27d6e13ceeebbc39ab36f40217231cdcbce6a1b1f61a5a35a2f', 420), ('validate-run-root.sh', 197915, '7b091eaafdbbd177103bdbf3e6db8baa54f01754f5f06348a8bea0c6f8882de7', 420), ('claim-run-rotation.py', 424757, '469e621d8bc2873938c3039d7752bdd07182ab3ce5e3c3787b8d697ddd570da0', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-domain-v1'] = (('claim-run.sh', 31181, '9d57dd4d733b7518cd92b046355e42c1bc3be89699d8f043bb39b221078135e2', 420), ('validate-run-root.sh', 198283, '86786a104ca9ad638c66d88eab7e55e93e07658ad7c74a030641b8b9773afa97', 420), ('claim-run-rotation.py', 424757, '77f803ed02e51a97d61f9b5dbd8a35cc78912f44d11c63024bb6d146d9d3a3c8', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-input-v1'] = (('claim-run.sh', 31181, '9817cce1cbbcea9bae7986b351d90f0f91508ec4c2ba4980c86c0c7d67958f1b', 420), ('validate-run-root.sh', 198786, 'b93cba7780730897b1f685d59f2a8b67f94bc901bef549757b10a96038c53495', 420), ('claim-run-rotation.py', 424757, 'bd105f7891639c45d3797be777264b9fd87e57012633effe33d8a41608beb7c5', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-narrow-v1'] = (('claim-run.sh', 31181, '7e48a6bf30ce0e0e1ada330b5d2bf4814d1252832bb9acc127cf9fe7116e6de8', 420), ('validate-run-root.sh', 203155, '34ee89c0a09813df33f9425b5407e2db12947c7b2112899404ddc597e9df089a', 420), ('claim-run-rotation.py', 424757, 'd00ea13dc9105cc47d63a3f2804d7a03d1feebd35c23191aeeb4dfcc3b52a8a0', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-grammar-v1'] = (('claim-run.sh', 31181, '2166ee84027e0426f65d3b94b80c0ee795a6124f73ac6f60c8f095903bc46a30', 420), ('validate-run-root.sh', 207849, 'b8e29f8a6beb08afd5a9d0051dc785af97b1e148c2819697143a16d7d12bb416', 420), ('claim-run-rotation.py', 424757, '931cb1465ce0f471931c83a65116ac8aa50604e0370df968e37f1afafa565d22', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-receiving-v1'] = (('claim-run.sh', 31181, '8141365fde516c89aa2b2720ea803b64195dfddf91d608b2ec7ac29edd0b8fea', 420), ('validate-run-root.sh', 209207, '4d1e40b41ed1c2221b3440ccc2ba9817b9619ef034e70fc0677a008ff77a75c4', 420), ('claim-run-rotation.py', 424757, '7c76c8f82c6a4811f8eac85e217e2e9f26513602fa7d4a4b963b0161b139bc16', 420), ('rotate-canonical-state.py', 208137, '9abf1b3b1033ff684ab1ee1aab0208db6e07bcb1e5b96849dc25ab8cd5ffcc78', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71508, '1f76dd75deace01d6ab94821961b0e668edf4a2203c067d64814f4c37d91a92f', 420), ('read-canonical-pair.py', 31958, '8f9a383ac523b2f4cdd390e7ac6b633ffd58904219ff56867044d6d286e8883d', 493))
SOURCE_PROFILES_V1['dg18-record-structure-v10'] = (('claim-run.sh', 31610, 'a4800c1aefc2cc24df5c72e34579375cf98b8b85b63b68e1b4ebcc1ac13b63be', 420), ('validate-run-root.sh', 262052, '76e976a82a53e0db36b0fa53aad6a6e0829b87a1e9f9e891a3941278bd3166f5', 420), ('claim-run-rotation.py', 427544, '1befa24cdaa26b5fceb1371f7556c54b211ba69b4ca7483bf465fd3ce9312b47', 420), ('rotate-canonical-state.py', 210014, '373440a8a99172660b8c48e7951518f1bdff13d87a98d87c6ef31f7f54e9cd37', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71521, '0bdcdfdb7806f3567184e7e32153f7382f91f0c6cab86c0ba0677f49037d6df7', 420), ('read-canonical-pair.py', 32808, '8d3785340b29218c0f597c23b774e9b661de4a8376cde6bed30460c62007e017', 493))
SOURCE_PROFILES_V1['dg18-strict-reader-v1'] = (('claim-run.sh', 31610, '143c65e886ee1954e77c6def7c56f0c17d4bd755e07de56bf6551e3a742391d2', 420), ('validate-run-root.sh', 222774, 'cc4fadfd438ce589c32e236b9e640862ab37270017cb5f50588cc557ce311399', 420), ('claim-run-rotation.py', 429495, 'aa57e341725ee70e676b07186965c2f4a6fd5dccedac45a09a11a7afea84f142', 420), ('rotate-canonical-state.py', 210410, '9669726c58b289c3c51b91f2c9de72094a9467fcad82cdc70e9fce6163d9d3a8', 493), ('canonical_hot_projection.py', 154777, '87d8fcc32ad489a42399ade854d83346194bcbdc1be2f3985ac0004c9f6f6d20', 493), ('canonical_custody.py', 48070, '1b614ccfec681f8eb4d0b7b3b8815e6edf52ae63516de26b47778fd0514b6b2e', 493), ('canonical_rotation_inputs.py', 66829, '949aa1de721fb6e151aa490692682a903a22385761716c47155729a07ae29be5', 420), ('canonical_typed_pair.py', 71521, '0bdcdfdb7806f3567184e7e32153f7382f91f0c6cab86c0ba0677f49037d6df7', 420), ('read-canonical-pair.py', 32808, '8d3785340b29218c0f597c23b774e9b661de4a8376cde6bed30460c62007e017', 493))

ORIGINAL14_SOURCE_PROFILES_V1 = tuple(rows for rows in SOURCE_PROFILES_V1.values() if rows[0][3] is None)
ORIGINAL14_SOURCE_PROFILE_V1 = SOURCE_PROFILES_V1["r0039-original14-windows"]

_HOST_ROOTS = ("/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc", "/dev", "/proc")
_PYTHON_DIRECTORY = "/implementaudit-python"
_PYTHON_ALIAS = _PYTHON_DIRECTORY + "/cpython"
_MARKER = b"implementaudit.continuity-mounted-source.v2\t"
_MAX_STDOUT = 8192
_MAX_STDERR = 32768
_TIMEOUT = 30
# Separately approved prospective Windows full-snapshot containment. This
# composes five owner calls; thin reads, freshness and test limits are unchanged.
_WINDOWS_CANONICAL_SNAPSHOT_TIMEOUT_V1 = 60

# The kernel Linux UAPI numbers are used when a Python build omits the constants.
_F_ADD_SEALS, _F_GET_SEALS, _ALL_SEALS = 1033, 1034, 15


class ContinuityTransportError(RuntimeError):
    def __init__(self, code, message, *, returncode=None, stdout=b"", stderr=b""):
        super().__init__(code + ": " + message)
        self.code = code
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def _refuse(suffix, message):
    raise ContinuityTransportError("CONTINUITY_TRANSPORT_" + suffix, message)


def _path(raw):
    if not isinstance(raw, (str, Path)):
        _refuse("SOURCE_REFUSED", "path must be an exact absolute pathname")
    raw = str(raw)
    path = Path(raw)
    if (not path.is_absolute() or str(path) != raw or ".." in path.parts
            or any(ord(char) < 32 for char in raw)):
        _refuse("SOURCE_REFUSED", "path spelling is not canonical absolute")
    return path


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


class _Directory:
    """Retain physical ancestors; verify names before returning any observation."""
    def __init__(self, path):
        self.nodes = []
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        try:
            parent = None
            for name in (path.anchor, *path.parts[1:]):
                fd = os.open(name, flags, dir_fd=parent)
                info = os.fstat(fd)
                self.nodes.append((parent, name, fd, (info.st_dev, info.st_ino, info.st_mode)))
                parent = fd
            self.fd = parent
            self.verify()
        except BaseException:
            self.close()
            raise

    def verify(self):
        for parent, name, fd, expected in self.nodes:
            for info in (os.fstat(fd), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                if not stat.S_ISDIR(info.st_mode) or (info.st_dev, info.st_ino, info.st_mode) != expected:
                    _refuse("SOURCE_CHANGED", "a retained directory or its pathname changed")

    def close(self):
        while self.nodes:
            os.close(self.nodes.pop()[2])


# POSIX executable bits are not Windows custody. This one current CORE8
# code identity uses the existing NTFS held-file contract on Windows only.
_WINDOWS_CORE8_PAIR_V1=('7cfd59d8569ad04221cd4779a803dfc451d5e47b2d4674ad657090564c6c174d',
    'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978')

_WINDOWS_DG18_CORE8_PAIR_V1 = ('1c00c1707443886a2eff09785fa945b8361f34fd1ee84b082a1326428456c3a7', 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978')

# Same existing Windows held-file contract for the distinct current CORE8 bytes.
_WINDOWS_DG17_DG18_CUSTODY_CORE8_PAIR_V1 = ('2405210c86bb842fcd3a1304e83f2a14eceb4c9f06a5d16f40c8a8e4531d4e28', 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978')

# Unchanged held-file contract for this exact new CORE8 source identity.
_WINDOWS_R4_CANARY_CORE8_PAIR_V1 = ('cade5a010143b131ac70758ef68d907c4238dc5a596f341cc1be108eb1a147a0', 'c24e2d9a171f8ab7dd0fdc78d8035a18044d5373e2f8e9bfd7f7de2e9b03b978')

_WINDOWS_R4_INITIALIZATION_CORE8_PAIR_V1 = ('ad0dac4014087970c4898bf574207a871b8e08929a605889e038fe4dfdec404d', 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a')

_WINDOWS_R5_WINDOWS_INITIALIZATION_CORE8_PAIR_V1 = ('7320327b903714358647bdee550bd795e087cc83db3b756e804264ad5bbf7be3', 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a')

_WINDOWS_R5_WINDOWS_CAPTURE_CORE8_PAIR_V1 = ('dce0e6af8ce69e63283d0ed5ad1496779d5f2c1b90024c79228af5e22df75d4c', 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a')

_WINDOWS_R5_WINDOWS_LOAD_BINDING_CORE8_PAIR_V1 = ('58b2d0a257f90fcf50a87e9b4f31789bdf2bea1574d75ff55bcef7f80fd8e1bc', 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a')

_WINDOWS_H0_TEMPLATE_CORE8_PAIR_V1 = ('9bce5c887cd89c2d2991b84f1bf765787e7a6b75a2eba29a8433c3a6c05f73a3', 'd51d7355a3ca90201cf90af7df16aeec413a02854b2553da0cb94653f248a59a')

_WINDOWS_DG17_OWNER_TIMEOUT_REASON_CORE8_PAIR_V1 = ('167a5c2570efbbfccd8aee506fde244118878c52ca0ae8c17af05bf22292e706', '9b23638dcc3b9d13c7297068132c68fee8c553b8ab27aab214685f1be29e8ece')

_WINDOWS_DG17_YIELD_SCHEDULE_OWNER_TREE_CORE8_PAIR_V1 = ('a58d27accd96b91c4fcd66efa9680360ca45394505b22572ea114541a1449728', '06ba1dd6e516348b1248bae502361b1e610c06a19950b9cd03ecdcc25575b562')

_WINDOWS_DG17_WINDOWS_JOB_COMPLETION_CORE8_PAIR_V1 = ('5b8f88cbf8d9ab5c2d9c3f5647887578eb7fd52913c673c6eb947f41ce8cb196', 'ee2bb6e5b49d56be8541816d3e906998b0083d8446d56c89667a7213a79acc13')
_WINDOWS_DG17_UNOWNED_CONTAINMENT_CORE8_PAIR_V1 = ('0a1966997827478a4aa017712be3b668b7896dc4fe97d6e8b7bc6e572e4277fb', '9ffd7a2ae38ba9c1fea49738168b26c840856d88be5b80f4532562ca09981d20')
_WINDOWS_DG17_OWNER_TEMPORARY_CORE8_PAIR_V1 = ('0815c06589f657a2ae467f7ebc1d106e6f0cc425f4b99ee4edce6b38ce5db353', '7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad')

# The exact current core uses the unchanged held-file contract on Windows only.
_WINDOWS_NATIVE_OWNER_PROFILE_CORE8_PAIR_V1 = ('d8cff91ec4ba64a6cec43922f359c40c96539d1e1d2544f796814d0441c12b71', '7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad')
_WINDOWS_DG18_A5_CORE8_PAIR_V1 = ('8ef82acf854b48bb2491eda99fc7a6015217d1b746f76e10ca45f29885aba7ac', '7787569b4bceb541c33ee3287f0a8297882caff5478687e84fc534077e4c28ad')
_WINDOWS_DG17_N07_CORE8_PAIR_V1 = ('084767d3b92877f4975abaae4cdad63c2a4ed78032253f8183910a850b7c87cb', '94f37bf2b237f75b09d92ae7570ad895500c8f1c82723b076629937e82395a7f')
_WINDOWS_DG17_SHARED_SUCCESSOR_CORE8_PAIR_V1 = ('b059b6d903b9852053d7db6d3dbc23992440091dc43b4847468b6acc5208f784', 'd6b3c0b268c4b2c0f40f2b718e23a1abf483d79ae8667eb8723b2e3c4b9b781f')
_WINDOWS_DG18_OR_CORE8_PAIR_V1 = ('0db7bc898cd39d005231655d4d3ca9b07731b4d3f6b9b752e2050d30185aa013', 'abfb621b9683d1e361a662ed43a21cf8841fc9e6496029ea10eb5fa1ad8c9489')
_WINDOWS_DG17_T14_CORE8_PAIR_V1 = ('81738e54b7475bb68ac6084e4200d194f5e7118e580c1aeab6a26820d29eb237', 'e5338b948554aef515f2373950594702cd527c5d9360b0d2589409e7bc9e77e3')
_WINDOWS_DG17_5S_CORE8_PAIR_V1 = ('dfcb8f4aa56552494da8d1c2fc144dadaba6703b4b7d0f211085c6c4ba4b5050', '9ff4ffb1503c4f12642ad5d87be15aefc70b07a09330aff64a93cd27ab1413b8')
_WINDOWS_DG18_OR_ROTATION_CORE8_PAIR_V1 = ('c059ad1b409d57cd878c0746820f533c85a22fe41fb218db63aadfff1101c26b', '9ff4ffb1503c4f12642ad5d87be15aefc70b07a09330aff64a93cd27ab1413b8')
_WINDOWS_DG17_CURRENT_PHASE_CORE8_PAIR_V1 = ('b3784da915d4b24e8610705a9cf4941a85f10bb32aa1b7e238537619a61a71d6', '360dd2014a4d7050ea21b122bb45401a00b657d7db3a2d33117c5f7a9048846d')
_WINDOWS_CLOSURE_F_W_FULL_CORE8_PAIR_V1 = ('448d05275ed37eda28ca93df0cee8aeed9c0ad466504441fee20aea0e06834d4', '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961')
_WINDOWS_DG18_WINDOW_CLOCK_CORE8_PAIR_V1 = ('19e789f945adfabe84eb4799b27dac25610dfaaa931103d4e8479bf8922dc0e0', '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961')
_WINDOWS_DG18_PRINCIPAL_PAIR_V1 = ('7163568a8808dee80532375c7e2731df6593a720c75b24d8cf1866357324b451', '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961')
_WINDOWS_DG18_NAMED_PAIR_V1 = ('2b5c5d39c0af34ff628c440017c26d9538ec984ae91d739b4f48c8c8a8e1da7c', '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961')

_WINDOWS_DG18_OPEN_VERIFIED_PAIR_V1 = ('c75d982ad3b387b46b791eea88250a018a224eb8ef3c41ec5aca8c1aa24d8ed9', '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961')

_WINDOWS_DG18_CLAIM_SCOPE_PAIR_V1 = ('2dae2799ca232c5149f7f57b317c27e63bb2122ce814a0922601c499ee587da7', '14dd009ba3a28fbb63449a50e48b7b81debb057d0d9af1e4b44e985f1ab82961')
_WINDOWS_R0007_RECURRENCE_INPUT_CORE8_PAIR_V1 = ('2476aa5f4d1883533fa3a8a93c923e8a3f9397fb6187c51f87565bb36ea19d96', '11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f')
_WINDOWS_DG18_R0007_COMBINED_PAIR_V1 = ('abcce86fe0da887df3b478139539154806390e78505a316e9e714cdabaa27a4c', '11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f')

_WINDOWS_DG18_TYPED_ADMISSION_PAIR_V1 = ('c723680ac06641c443510cabcf2513ebd68f01714bb289fab66339c9c6041588', '11d80e5a89bf09cba88d9a0012e0afaa8d65a3a3b6b6f543ea52c9f53ac2076f')

_WINDOWS_COMMISSION03_CLOSURE_CORE8_PAIR_V1 = ('bd4e6a9c5f2eda56e970406de1cf8afadd54e1604fa486aeef749783d3084042', 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f')

_WINDOWS_DG18_COMPLEMENTARY_ADOPTED_PAIR_V1 = ('e420b47fd4a377b48177227531ef8d81d465194cae024efa7496817becb479ab', 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f')

_WINDOWS_DG18_NATIVE_COMPATIBILITY_PAIR_V1 = ('ed73a5ecce6ecf7083580e369f320c1306e496df3ef1375165380a7c2252b7c3', 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f')

_WINDOWS_DG18_MANAGED_NAMED_PAIR_V1 = ('3ad89898aeb6b0254f685429d81a1403781cc5593808158e3a0b26ce228c50e3', 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f')

_WINDOWS_DG18_REALHOST_0175_PAIR_V1 = ('4b5a36bb92bfd3159c25b27876ca2765cf83ffd10e9edc8618b24c27485f95cd', 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f')
_WINDOWS_DG18_FINAL_ADMISSION_PAIR_V1 = ('32800a014a1f0e7cb6cedca9be98fa9b75c7126e9b1cfa1fd2cd4e323854aedd', 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f')
_WINDOWS_DG18_ORDINARY_PROGRESS_PAIR_V1 = ('ec0815ae344b4c7b636304b2a570c0e667605db1ab92d99d7e198f0411957d78', '0a4d924300577efdb172fe4589b1057d8ffd8094d5c1dea43ce6d259679ede1c')

_TYPED_BUDGETS = (
    (SOURCE_PROFILES_V1["dg18-typed-continuity-v1"], 1160181),
    (SOURCE_PROFILES_V1["dg18-selected-action-v1"], 1159657),
    (SOURCE_PROFILES_V1["dg18-serial-archive-v1"], 1154766),
    (SOURCE_PROFILES_V1["dg18-receiving-v1"], 1153340),
    (SOURCE_PROFILES_V1["dg18-lifecycle-v1"], 1152879),
    (SOURCE_PROFILES_V1["dg18-window-v2-projection-v1"], 1153585),
    (SOURCE_PROFILES_V1["dg18-discharge-v1"], 1153751),
    (SOURCE_PROFILES_V1["dg18-bracket-v1"], 1154901),
    (SOURCE_PROFILES_V1["dg18-counter-v1"], 1157959),
    (SOURCE_PROFILES_V1["dg18-review-binding-v1"], 1158133),
    (SOURCE_PROFILES_V1["dg18-retention-close-v1"], 1158273),
    (SOURCE_PROFILES_V1["dg18-owner-heap-v1"], 1158542),
    (SOURCE_PROFILES_V1["dg18-recovery-fence-v1"], 1158765),
    (SOURCE_PROFILES_V1["dg18-join-reuse-v1"], 1158624),
    (SOURCE_PROFILES_V1["dg18-phase-evidence-v1"], 1158261),
    (SOURCE_PROFILES_V1["dg18-phase-fields-v1"], 1158839),
    (SOURCE_PROFILES_V1["dg18-phase-status-v1"], 1158353),
    (SOURCE_PROFILES_V1["dg18-phase-admission-v1"], 1158324),
    (SOURCE_PROFILES_V1["dg18-phase-outcome-v1"], 1155444),
    (SOURCE_PROFILES_V1["dg18-phase-interval-v1"], 1154563),
    (SOURCE_PROFILES_V1["dg18-phase-live-v1"], 1153033),
    (SOURCE_PROFILES_V1["dg18-phase-physical-v1"], 1153935),
    (SOURCE_PROFILES_V1["dg18-phase-declaration-v1"], 1153870),
    (SOURCE_PROFILES_V1["dg18-phase-boundary-v1"], 1155908),
    (SOURCE_PROFILES_V1["dg18-phase-receiving-v1"], 1156163),
    (SOURCE_PROFILES_V1["dg18-phase-scope-v1"], 1156291),
    (SOURCE_PROFILES_V1["dg18-phase-selection-v1"], 1156383),
    (SOURCE_PROFILES_V1["dg18-phase-membership-v1"], 1155995),
    (SOURCE_PROFILES_V1["dg18-record-selection-v1"], 1161768),
    (SOURCE_PROFILES_V1["dg18-epoch-scope-v1"], 1161971),
    (SOURCE_PROFILES_V1["dg18-discovery-v1"], 1163254),
    (SOURCE_PROFILES_V1["dg18-phase-observation-v1"], 1163335),
    (SOURCE_PROFILES_V1["dg18-handoff-exclusive-v1"], 1163504),
    (SOURCE_PROFILES_V1["dg18-fence-boundary-v1"], 1176225),
    (SOURCE_PROFILES_V1["dg18-capture-bank-v1"], 1176540),
    (SOURCE_PROFILES_V1["dg18-stream-identity-v1"], 1177303),
    (SOURCE_PROFILES_V1["dg18-declaration-syntax-v1"], 1183541),
    (SOURCE_PROFILES_V1["dg18-comment-boundary-v1"], 1183595),
    (SOURCE_PROFILES_V1["dg18-expansion-extent-v1"], 1183958),
    (SOURCE_PROFILES_V1["dg18-invocation-roles-v1"], 1189203),
    (SOURCE_PROFILES_V1["dg18-writer-effects-v1"], 1192061),
    (SOURCE_PROFILES_V1["dg18-field-ownership-v1"], 1196343),
    (SOURCE_PROFILES_V1["dg18-positive-domain-v1"], 1201230),
    (SOURCE_PROFILES_V1["dg18-stage-reading-v1"], 1206906),
    (SOURCE_PROFILES_V1["dg18-quote-wrapper-v1"], 1212956),
    (SOURCE_PROFILES_V1["dg18-alias-boundary-v1"], 1213607),
    (SOURCE_PROFILES_V1["dg18-apostrophe-alias-v1"], 1216209),
    (SOURCE_PROFILES_V1["dg18-scalar-producer-v1"], 1216350),
    (SOURCE_PROFILES_V1["dg18-battery-corrective-v1"], 1216620),
    (SOURCE_PROFILES_V1["dg18-phase-custody-v1"], 1216919),
    (SOURCE_PROFILES_V1["dg18-bank-discovery-v1"], 1217924),
    (SOURCE_PROFILES_V1["dg18-retained-identity-v1"], 1220177),
    (SOURCE_PROFILES_V1["dg18-physical-member-v1"], 1222512),
    (SOURCE_PROFILES_V1["dg18-live-phase-v1"], 1224576),
    (SOURCE_PROFILES_V1["dg18-selector-scope-v1"], 1227271),
    (SOURCE_PROFILES_V1["dg18-phase-record-v1"], 1228336),
    (SOURCE_PROFILES_V1["dg18-andon-layout-v1"], 1229833),
    (SOURCE_PROFILES_V1["dg18-live-line-v1"], 1230557),
    (SOURCE_PROFILES_V1["dg18-record-binding-v1"], 1232479),
    (SOURCE_PROFILES_V1["dg18-record-owner-v1"], 1233445),
    (SOURCE_PROFILES_V1["dg18-lesson-proof-v1"], 1234386),
    (SOURCE_PROFILES_V1["dg18-chain-scope-v1"], 1235132),
    (SOURCE_PROFILES_V1["dg18-record-domain-v1"], 1235500),
    (SOURCE_PROFILES_V1["dg18-record-input-v1"], 1236003),
    (SOURCE_PROFILES_V1["dg18-record-narrow-v1"], 1240372),
    (SOURCE_PROFILES_V1["dg18-record-grammar-v1"], 1245066),
    (SOURCE_PROFILES_V1["dg18-record-receiving-v1"], 1246424),
    (SOURCE_PROFILES_V1["dg18-record-structure-v10"], 1305225),
    (SOURCE_PROFILES_V1["dg18-strict-reader-v1"], 1268294),
)


def _typed_budget(profile):
    for exact, allocation in _TYPED_BUDGETS:
        if profile == exact or (os.name == "nt" and profile == tuple((*row[:3], None) for row in exact)):
            return allocation
    return None


def source_budget_v1(profiles):
    """Each distinct typed profile gets only its own exact measured allocation."""
    if len(profiles) == 1:
        return _typed_budget(profiles[0]) or 1024 * 1024
    return 1024 * 1024


SOURCE_PROFILES_V1['composite-20261209-commission03-posix-population-v1-core'] = (('claim-run.sh', 32290, 'bc232d2dd54bdd1b7c867cf801b294fff3c4abe6155fd3cb59211de13a146bb4', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 292418, '55d1aab402cfb90bca359a8308e0802bc8741590ddd1435ed90f729a7bb03f3a', 420), ('rotate-canonical-state.py', 139564, '5d5df3b566313a6d392debfdbe6a589e62164ebb9d502ac5654804f95b5e292f', 493), ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493), ('canonical_custody.py', 36367, 'd52369e56c9e06d0b10b43ddffbae8f353c37b53aac8f7642bbaea356c31a389', 493), ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420), ('read-canonical-pair.py', 27024, '733964e51ed4d65ebf8bdfba0e63cae1942e3697cab6a5cb95825d1a62f97b8c', 493))
SOURCE_PROFILES_V1['composite-20261209-commission03-event-wait-v1-core'] = (('claim-run.sh', 32290, '870e98527fec68d790bf4b3fca77d64b6bc5ed2074151dfd1a5e0489dd6e8588', 420), ('validate-run-root.sh', 128888, 'fffefcbdea963b5f7d057748247344085b8cef23d8e200322c9eb7dd9cdb049f', 420), ('claim-run-rotation.py', 292418, '1914b86da118f454711bae7cd3b4c8fd5f122c5b4e9009cf8d59cabaf4dcb31f', 420), ('rotate-canonical-state.py', 139564, 'bab5481a93f93a225e264cd2f69585f028e2e13c28cc0a8a6b79020027702829', 493), ('canonical_hot_projection.py', 94767, '6ff0fe3414f1f5af67f5cdb099062985852adabb81669acff864a625727d6254', 493), ('canonical_custody.py', 39946, '0cab14175f5076fd063dde5f8b59f87300ca93ca05dd97c57e492ca63836da99', 493), ('canonical_rotation_inputs.py', 27931, '33c9ae520aa7c9695a03a6849e8eb8a919449f2c6af36ac0bf757eb901ba91e3', 420), ('read-canonical-pair.py', 27024, '3118d66b34568205b0999d6b83a1438817922195824ff2313e2773987f279a95', 493))

def _windows_core_profile_v1(profile):
    if _typed_budget(profile) or profile in (
        SOURCE_PROFILES_V1['composite-20261209-commission03-posix-population-v1-core'],
        SOURCE_PROFILES_V1['composite-20261209-commission03-event-wait-v1-core']):
        return True
    return len(profile)==8 and tuple(row[2] for row in profile[:2]) in (
        _WINDOWS_CORE8_PAIR_V1, _WINDOWS_DG18_CORE8_PAIR_V1,
        _WINDOWS_DG17_DG18_CUSTODY_CORE8_PAIR_V1, _WINDOWS_R4_CANARY_CORE8_PAIR_V1, _WINDOWS_R4_INITIALIZATION_CORE8_PAIR_V1, _WINDOWS_R5_WINDOWS_INITIALIZATION_CORE8_PAIR_V1, _WINDOWS_R5_WINDOWS_CAPTURE_CORE8_PAIR_V1, _WINDOWS_R5_WINDOWS_LOAD_BINDING_CORE8_PAIR_V1, _WINDOWS_H0_TEMPLATE_CORE8_PAIR_V1, _WINDOWS_DG17_OWNER_TIMEOUT_REASON_CORE8_PAIR_V1, _WINDOWS_DG17_YIELD_SCHEDULE_OWNER_TREE_CORE8_PAIR_V1, _WINDOWS_DG17_WINDOWS_JOB_COMPLETION_CORE8_PAIR_V1, _WINDOWS_DG17_UNOWNED_CONTAINMENT_CORE8_PAIR_V1, _WINDOWS_DG17_OWNER_TEMPORARY_CORE8_PAIR_V1, _WINDOWS_NATIVE_OWNER_PROFILE_CORE8_PAIR_V1,
        _WINDOWS_DG18_A5_CORE8_PAIR_V1, _WINDOWS_DG17_N07_CORE8_PAIR_V1, _WINDOWS_DG17_CURRENT_PHASE_CORE8_PAIR_V1,
        _WINDOWS_DG17_SHARED_SUCCESSOR_CORE8_PAIR_V1, _WINDOWS_DG18_OR_CORE8_PAIR_V1, _WINDOWS_DG17_T14_CORE8_PAIR_V1, _WINDOWS_DG17_5S_CORE8_PAIR_V1, _WINDOWS_DG18_OR_ROTATION_CORE8_PAIR_V1,
        _WINDOWS_CLOSURE_F_W_FULL_CORE8_PAIR_V1, _WINDOWS_DG18_WINDOW_CLOCK_CORE8_PAIR_V1, _WINDOWS_DG18_PRINCIPAL_PAIR_V1, _WINDOWS_DG18_NAMED_PAIR_V1, _WINDOWS_DG18_OPEN_VERIFIED_PAIR_V1, _WINDOWS_DG18_CLAIM_SCOPE_PAIR_V1, _WINDOWS_R0007_RECURRENCE_INPUT_CORE8_PAIR_V1, _WINDOWS_DG18_R0007_COMBINED_PAIR_V1, _WINDOWS_DG18_TYPED_ADMISSION_PAIR_V1, _WINDOWS_COMMISSION03_CLOSURE_CORE8_PAIR_V1, _WINDOWS_DG18_COMPLEMENTARY_ADOPTED_PAIR_V1, _WINDOWS_DG18_NATIVE_COMPATIBILITY_PAIR_V1, _WINDOWS_DG18_MANAGED_NAMED_PAIR_V1, _WINDOWS_DG18_REALHOST_0175_PAIR_V1, _WINDOWS_DG18_FINAL_ADMISSION_PAIR_V1, _WINDOWS_DG18_ORDINARY_PROGRESS_PAIR_V1)

def _platform_source_profile_v1(profile):
    if os.name=='nt' and _windows_core_profile_v1(profile):
        return tuple((*row[:3],None) for row in profile)
    return profile


def source_profiles_for_helpers_v1(claim_raw, validate_raw):
    pair = tuple((len(raw), hashlib.sha256(raw).hexdigest()) for raw in (claim_raw, validate_raw))
    return tuple(_platform_source_profile_v1(rows) for rows in SOURCE_PROFILES_V1.values()
                 if tuple((row[1], row[2]) for row in rows[:2]) == pair)


def _source_profile(source_rows):
    if (type(source_rows) is not tuple or not source_rows
            or any(type(row) is not tuple or len(row) != 2 or type(row[1]) is not bytes
                   for row in source_rows)):
        _refuse("SOURCE_REFUSED", "exact immutable source population required")
    identity = tuple((_path(path).name, len(raw), hashlib.sha256(raw).hexdigest())
                     for path, raw in source_rows)
    matches = [profile for profile in SOURCE_PROFILES_V1.values()
               if tuple(row[:3] for row in profile) == identity]
    if len(matches) != 1:
        _refuse("SOURCE_REFUSED", "source bytes are outside the qualified closure")
    return _platform_source_profile_v1(matches[0])


def _sources(owner, source_rows, expected_dir, before=None):
    profile = _source_profile(source_rows)
    observed, manifests = [], []
    for entry, (name, size, digest, mode) in zip(source_rows, profile):
        if type(entry) is not tuple or len(entry) != 2 or type(entry[1]) is not bytes:
            _refuse("SOURCE_REFUSED", "source members must be immutable path/bytes pairs")
        path, raw = _path(entry[0]), entry[1]
        if path != expected_dir / name or len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
            _refuse("SOURCE_REFUSED", "source path or bytes are outside the qualified closure")
        first = path.lstat()
        if (not stat.S_ISREG(first.st_mode) or first.st_nlink != 1
                or stat.S_IMODE(first.st_mode) != mode or first.st_size != size):
            _refuse("SOURCE_REFUSED", "source type, link count, mode, or size changed")
        # The unchanged owner traverses from the filesystem anchor through held,
        # non-following directories and leaf; no path-read fallback is allowed.
        acquired, kind = owner._read_repository_path(path, maximum=size)
        final = path.lstat()
        identity = _identity(final)
        if (kind != "file" or acquired != raw or _identity(first) != identity
                or before is not None and identity != before[len(observed)]):
            _refuse("SOURCE_CHANGED", "source changed across acquisition or execution")
        observed.append(identity)
        manifests.append(dict(name=name, path=str(path), bytes=size, sha256=digest, mode=mode))
    return tuple(observed), manifests


def _arguments(arguments):
    valid = type(arguments) is tuple and all(type(value) is str for value in arguments)
    if valid and arguments == ("--current-controller",):
        return
    if valid and len(arguments) == 2:
        command, value = arguments
        if command == "--require-current-continuity" and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", value):
            return
        if command == "--verify-resume-receipt" and re.fullmatch(
                r"refs/implementaudit/continuity-receipts/[a-z0-9][a-z0-9-]{0,47}/G[0-9A-F]{4}@[0-9a-f]{40}", value):
            return
    _refuse("COMMAND_REFUSED", "only exact current/require/verify arguments are admitted")


def _trusted(name):
    path = Path("/usr/bin") / name
    try:
        resolved = path.resolve(strict=True)
        if not stat.S_ISREG(resolved.stat().st_mode) or not os.access(resolved, os.X_OK):
            raise OSError("not executable")
        for part in (resolved, *resolved.parents):
            info = part.lstat()
            if info.st_uid != 0 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
                raise OSError("host tool is outside root-owned custody")
        return str(resolved)
    except OSError as exc:
        raise ContinuityTransportError("CONTINUITY_TRANSPORT_UNAVAILABLE",
                                       "trusted host executable unavailable: " + name) from exc


def _environment():
    result = dict(PATH=_PYTHON_DIRECTORY + ":/usr/bin:/bin", LC_ALL="C", PYTHONDONTWRITEBYTECODE="1",
                  PYTHONNOUSERSITE="1", PYTHONSAFEPATH="1", GIT_ATTR_NOSYSTEM="1",
                  GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null",
                  GIT_CONFIG_NOSYSTEM="1", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
                  GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_EXTERNAL_DIFF="",
                  GIT_PAGER="cat", PAGER="cat")
    config = {"core.fsmonitor": "false", "core.hooksPath": "/dev/null", "protocol.allow": "never",
              "protocol.ext.allow": "never", "credential.helper": "", "core.sshCommand": "",
              "submodule.recurse": "false"}
    result["GIT_CONFIG_COUNT"] = str(len(config))
    for index, (key, value) in enumerate(config.items()):
        result["GIT_CONFIG_KEY_" + str(index)] = key
        result["GIT_CONFIG_VALUE_" + str(index)] = value
    return result


def _capture(command, *, repository, environment, descriptors=(), maximum_stdout=_MAX_STDOUT):
    if type(maximum_stdout) is not int or not _MAX_STDOUT <= maximum_stdout <= 32 * 1024**2:
        _refuse("OUTPUT_BOUND", "unknown capture output contract")
    streams = [bytearray(), bytearray()]
    process = subprocess.Popen(command, cwd=repository, env=environment, pass_fds=descriptors,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                start_new_session=True)
    deadline = time.monotonic() + _TIMEOUT
    try:
        with selectors.DefaultSelector() as selector:
            for index, stream in enumerate((process.stdout, process.stderr)):
                selector.register(stream, selectors.EVENT_READ, index)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    _refuse("TIMEOUT", "readonly owner exceeded its execution bound")
                for key, _ in selector.select(remaining):
                    block = os.read(key.fileobj.fileno(), 8192)
                    if not block:
                        selector.unregister(key.fileobj)
                        continue
                    streams[key.data].extend(block)
                    if len(streams[key.data]) > (maximum_stdout, _MAX_STDERR)[key.data]:
                        _refuse("OUTPUT_BOUND", "readonly owner exceeded its output bound")
        process.wait(timeout=max(0.01, deadline - time.monotonic()))
    except BaseException as exc:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
        if isinstance(exc, ContinuityTransportError):
            exc.returncode, exc.stdout, exc.stderr = process.returncode, bytes(streams[0]), bytes(streams[1])
        raise
    finally:
        process.stdout.close()
        process.stderr.close()
    return process.returncode, bytes(streams[0]), bytes(streams[1])


_CHILD = r'''
import sys
sys.dont_write_bytecode = True
import hashlib,json,os,pathlib,stat
request=json.loads(sys.argv[1])
if os.getcwd()!=request["repository"]:
    raise RuntimeError("declared repository cwd changed")
startup=dict(profile="ISOLATED_CPYTHON_V1",isolated=bool(sys.flags.isolated),
             no_site=bool(sys.flags.no_site),dont_write_bytecode=bool(sys.flags.dont_write_bytecode))
if startup!=request["startup"] or sys.executable!=request["python"] or not sys.dont_write_bytecode:
    raise RuntimeError("Python startup is not the isolated private alias")
alias=pathlib.Path(sys.executable)
if (not stat.S_ISREG(alias.lstat().st_mode) or
    not os.statvfs(alias).f_flag & os.ST_RDONLY or
    not os.path.samestat(alias.stat(),pathlib.Path(request["host_python"]).stat())):
    raise RuntimeError("Python alias is not the readonly trusted host binary")
observed=[]
for row in request["members"]+request["startup_members"]:
    path=pathlib.Path(row["path"])
    for parent in (path.parent,*path.parents):
        info=parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or not os.statvfs(parent).f_flag & os.ST_RDONLY:
            raise RuntimeError("source ancestor is not physical and readonly")
    before=path.lstat()
    with path.open("rb") as stream:
        opened=os.fstat(stream.fileno())
        raw=stream.read(row["bytes"]+1)
        after=os.fstat(stream.fileno())
    identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or
        stat.S_IMODE(before.st_mode)!=row["mode"] or
        not identity(before)==identity(opened)==identity(after)==identity(path.lstat()) or
        len(raw)!=row["bytes"] or hashlib.sha256(raw).hexdigest()!=row["sha256"] or
        not os.statvfs(path).f_flag & os.ST_RDONLY):
        raise RuntimeError("mounted source differs from sealed closure")
    observed.append(dict(row,links=before.st_nlink,readonly=True))
members=observed[:len(request["members"])]
startup_members=observed[len(request["members"]):]
if sorted(p.name for p in pathlib.Path(members[0]["path"]).parent.iterdir())!=sorted(r["name"] for r in members):
    raise RuntimeError("mounted source population is not closed")
if sorted(p.name for p in alias.parent.iterdir())!=sorted([alias.name]+[r["name"] for r in startup_members]):
    raise RuntimeError("private Python startup population is not closed")
message=json.dumps(dict(repository=os.getcwd(),members=members,startup=startup,startup_members=startup_members),sort_keys=True,separators=(",",":"))
sys.stderr.write("implementaudit.continuity-mounted-source.v2\t"+message+"\n")
sys.stderr.flush()
os.execv(request["bash"],[request["bash"],request["members"][0]["path"],*request["arguments"]])
'''


def _windows_parent_python_v1(repository):
    # Bind the actual already-running interpreter, never a target PATH shim.
    path=Path(sys.executable).resolve(strict=True)
    info=path.lstat()
    if (not stat.S_ISREG(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400
            or path.is_relative_to(Path(repository).resolve())):
        _refuse('STARTUP_REFUSED','Windows parent interpreter is not outside target custody')
    return str(path).replace('\\','/')


def _windows_parent_python_identity_v1(repository):
    # The nested claim-only validator selects ``python`` by name from PATH. Bind
    # that name to this exact parent image so no ambient launcher can answer.
    path=Path(_windows_parent_python_v1(repository))
    alias=path.with_name('python.exe')
    try:
        before=path.lstat()
        with path.open('rb') as stream:raw=stream.read(64*1024**2+1)
        after=path.lstat()
        same=alias.is_file() and not alias.is_symlink() and os.path.samefile(alias,path)
    except OSError:
        _refuse('STARTUP_REFUSED','Windows parent interpreter is unreadable')
    if not same or len(raw)>64*1024**2 or len(raw)!=before.st_size or _identity(before)!=_identity(after):
        _refuse('STARTUP_REFUSED','Windows parent interpreter is not one stable python.exe image')
    return dict(path=str(path).replace('\\','/'),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def _original14_call(owner, route, repository, sources, arguments):
    """Preserve published R0039's held eight-member Windows read domain."""
    import contextlib
    import io
    import tempfile
    profile = _source_profile(sources)
    if profile not in ORIGINAL14_SOURCE_PROFILES_V1 and not (os.name=="nt" and _windows_core_profile_v1(profile)):
        _refuse("SOURCE_REFUSED", "original14 source population differs")
    readonly = (arguments in (("--current-controller",), ("--observe-current-continuity",))
                or (type(arguments) is tuple and len(arguments) == 2
                    and arguments[0] in {"--require-current-continuity", "--verify-resume-receipt"}
                    and type(arguments[1]) is str))
    if not readonly:
        _refuse("COMMAND_REFUSED", "original14 accepts only fixed read operations")
    if os.name != "nt":
        _refuse("UNSUPPORTED_HOST", "original14 private transport requires qualified Windows custody")
    if route is None:
        _refuse("UNAVAILABLE", "fixed caller host route is required")
    repository = _path(repository)
    environment = owner._native_child_environment(route)
    interpreter = None
    if _windows_core_profile_v1(profile):
        interpreter=_windows_parent_python_identity_v1(repository)
        environment["IMPLEMENTAUDIT_PYTHON"]=interpreter['path']
        # Only the verified parent directory precedes the fixed route PATH.
        environment["PATH"]=str(Path(interpreter['path']).parent)+os.pathsep+environment["PATH"]
    environment.update(GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1',
                       GIT_TERMINAL_PROMPT='0', GIT_CONFIG_SYSTEM=os.devnull)
    config = {'core.fsmonitor': 'false', 'core.hooksPath': os.devnull,
              'protocol.allow': 'never', 'protocol.ext.allow': 'never',
              'credential.helper': '', 'core.sshCommand': '', 'submodule.recurse': 'false',
              'core.longpaths': 'true'}
    environment['GIT_CONFIG_COUNT'] = str(len(config))
    for index, (key, value) in enumerate(config.items()):
        environment['GIT_CONFIG_KEY_' + str(index)] = key
        environment['GIT_CONFIG_VALUE_' + str(index)] = value
    def source_rows():
        rows = []
        for (path, raw), (name, size, digest, _) in zip(sources, profile):
            path = _path(path)
            if path.name != name or path.parent != _path(sources[0][0]).parent:
                _refuse("SOURCE_REFUSED", "original14 sibling path differs")
            before = path.lstat()
            actual, kind = owner._read_repository_path(path, maximum=size)
            after = path.lstat()
            if kind != 'file' or actual != raw or _identity(before) != _identity(after):
                _refuse("SOURCE_CHANGED", "original14 source changed during acquisition")
            rows.append(dict(name=name, path=str(path), bytes=size, sha256=digest,
                             mode=stat.S_IMODE(after.st_mode), links=1, held=True))
        return rows
    rows = source_rows()
    raw_by_name = {Path(path).name: raw for path, raw in sources}
    custody = owner._native_module_from_bytes(raw_by_name['canonical_custody.py'],
        _path(sources[0][0]).with_name('canonical_custody.py'),
        '_r0035_original14_private_custody', '$native.original14.private_custody')
    closure = Path(tempfile.mkdtemp(prefix='implementaudit-r0035-original14-'))
    expected = []
    try:
        for name, raw in raw_by_name.items():
            path = closure / name
            with path.open('xb') as stream:
                stream.write(raw)
            expected.append((path, raw))
        with contextlib.ExitStack() as stack:
            directory = stack.enter_context(custody.Directory(closure))
            if set(directory.names()) != set(raw_by_name):
                _refuse("SOURCE_CHANGED", "original14 private closure population differs")
            retained = []
            for path, raw in expected:
                held = stack.enter_context(custody.File(directory, path.name, maximum=len(raw)))
                if held.read() != raw:
                    _refuse("SOURCE_CHANGED", "original14 private closure bytes changed")
                retained.append(held)
            with contextlib.redirect_stdout(io.StringIO()):
                bash = route.trusted_host_executable(repository, 'bash')
                claim_path = route.bash_script_path(closure / 'claim-run.sh')
                validate_path = route.bash_script_path(closure / 'validate-run-root.sh')
            pair = (hashlib.sha256(raw_by_name['claim-run.sh']).hexdigest(),
                    hashlib.sha256(raw_by_name['validate-run-root.sh']).hexdigest())
            result = subprocess.run([str(bash), '-c', owner._NATIVE_R0011_CHILD_BOOTSTRAP,
                claim_path, claim_path, validate_path, *pair, *arguments], cwd=repository,
                env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=30, check=False)
            for held in retained:
                held.verify()
            if set(directory.names()) != set(raw_by_name) or source_rows() != rows:
                _refuse("SOURCE_CHANGED", "original14 closure changed during execution")
            if interpreter is not None and _windows_parent_python_identity_v1(repository) != interpreter:
                _refuse("SOURCE_CHANGED", "original14 parent interpreter changed during execution")
            marker = ('implementaudit-native-r0011-child-v1\t' + pair[0] + '\t' + pair[1]).encode()
            if (result.returncode or len(result.stdout) > 8192 or len(result.stderr) > 16384
                    or result.stderr.splitlines().count(marker) != 1):
                _refuse("OWNER_REFUSED", "original14 continuity owner refused or changed")
            executed = dict(schema='implementaudit.continuity-windows-source-closure.v1',
                            repository=str(repository), members=rows,
                            custody='WINDOWS_HELD_FILES_V1')
            if interpreter is not None:
                executed['interpreter'] = interpreter
            return dict(returncode=result.returncode, stdout=result.stdout,
                stderr=b'\n'.join(line for line in result.stderr.splitlines() if line != marker),
                closure=executed)
    finally:
        try:
            owner._native_cleanup_private_closure(closure, expected)
        except ValueError as exc:
            # A typed transport refusal keeps the caller's exit contract.
            raise ContinuityTransportError("CONTINUITY_TRANSPORT_CLEANUP_REFUSED", str(exc)) from exc


def call_readonly_v1(owner, *, repository, sources, arguments, route=None):
    """Return observed closure/streams/exit only after every source fence closes.

    ``sources`` is the ordered immutable tuple of (absolute pathname, bytes).
    Caller-held acquisition and this adapter's own exact loaded-byte pin remain
    caller responsibilities. Returned dictionaries are observations, never native
    authority tokens. Any owner stderr/nonzero exit remains visible to the caller.
    """
    if (type(sources) is tuple and len(sources) >= 2
            and all(type(row) is tuple and len(row) == 2 and type(row[1]) is bytes for row in sources[:2])
            and tuple(hashlib.sha256(row[1]).hexdigest() for row in sources[:2]) in
                {tuple(row[2] for row in profile[:2]) for profile in ORIGINAL14_SOURCE_PROFILES_V1}):
        return _original14_call(owner, route, repository, sources, arguments)
    if os.name=="nt" and _windows_core_profile_v1(_source_profile(sources)):
        return _original14_call(owner,route,repository,sources,arguments)
    _arguments(arguments)
    return _call_posix_v1(owner, repository=repository, sources=sources, arguments=arguments)


def _call_posix_v1(owner, *, repository, sources, arguments=(), canonical_run=None):
    if (sys.platform != "linux" or os.name != "posix" or not hasattr(os, "memfd_create")
            or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY")
            or os.open not in os.supports_dir_fd or os.stat not in os.supports_dir_fd):
        _refuse("UNSUPPORTED_HOST", "qualified Linux memfd/directory semantics are required")
    import fcntl
    repository = _path(repository)
    source_dir = _path(str(Path(__file__).absolute().parents[1] / "skills/implementaudit/scripts"))
    environment = _environment()
    if canonical_run is not None:
        environment["TMPDIR"] = "/__implementaudit_native_snapshot/tmp"
    bwrap, bash, python, git = (_trusted(name) for name in ("bwrap", "bash", "python3", "git"))
    directories, descriptors = [], []
    result = None
    captured = (None, b"", b"")
    try:
        source_pin = _Directory(source_dir)
        directories.append(source_pin)
        repo_pin = _Directory(repository)
        directories.append(repo_pin)
        before, manifests = _sources(owner, sources, source_dir)
        status, stdout, stderr = _capture([git, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir"],
                                          repository=repository, environment=environment)
        roots = stdout.decode("utf-8", "strict").splitlines()
        if status or stderr or len(roots) != 2 or roots[0] != str(repository):
            _refuse("REPOSITORY_REFUSED", "declared cwd is not the exact Git worktree")
        common = _path(roots[1])
        common_pin = _Directory(common)
        directories.append(common_pin)
        for path in (source_dir, repository, common):
            if path == Path("/") or any(path.is_relative_to(Path(root)) for root in (*_HOST_ROOTS, _PYTHON_DIRECTORY)):
                _refuse("TOPOLOGY_REFUSED", "source/data topology overlaps trusted host mounts")
        command = [bwrap, "--unshare-user", "--unshare-net", "--cap-drop", "ALL", "--die-with-parent", "--clearenv"]
        for root in _HOST_ROOTS:
            if root != "/dev" and Path(root).exists():
                command += ["--ro-bind", root, root]
        # A normal ro-bind is nodev: Bash/Git require the harmless null sink and
        # Bash process substitution requires /dev/fd. Expose no other devices.
        command += ["--dev-bind", "/dev/null", "/dev/null",
                    "--symlink", "/proc/self/fd", "/dev/fd"]
        bindings = {repository: repo_pin.fd, common: common_pin.fd}
        for path, fd in sorted(bindings.items(), key=lambda item: len(item[0].parts)):
            command += ["--ro-bind-fd", str(fd), str(path)]
        # All source ancestors are synthetic except a possible containing data
        # bind. Replace its first source-bearing child with private tmpfs, so a
        # host rename/replacement cannot redirect any nested helper reopen.
        overlaps = [path for path in bindings if source_dir.is_relative_to(path)]
        overlay = None
        if overlaps:
            containing = min(overlaps, key=lambda path: len(path.parts))
            relative = source_dir.relative_to(containing)
            if not relative.parts:
                _refuse("TOPOLOGY_REFUSED", "source directory cannot be a data bind root")
            overlay = containing / relative.parts[0]
            if any(path.is_relative_to(overlay) for path in bindings):
                _refuse("TOPOLOGY_REFUSED", "source overlay would hide Git custody")
            command += ["--tmpfs", str(overlay)]
        command += ["--dir", str(source_dir), "--dir", _PYTHON_DIRECTORY,
                    "--ro-bind", python, _PYTHON_ALIAS]
        # The binary alias retains this private parent in rebuilt PATHs. Nested
        # shell Python uses isolated no-site wrappers. R0039's exact tokenizer
        # call selects -I -B itself; its trusted host dependency stays separate
        # from this source closure and is never supplied by repository cwd.
        wrapper = ("#!" + bash + "\nexec " + _PYTHON_ALIAS + ' -I -S -B "$@"\n').encode("utf-8")
        startup_members = [dict(name=name, path=_PYTHON_DIRECTORY + "/" + name,
                               bytes=len(wrapper), sha256=hashlib.sha256(wrapper).hexdigest(), mode=0o755)
                           for name in ("python", "python3")]
        startup = dict(profile="ISOLATED_CPYTHON_V1", isolated=True, no_site=True, dont_write_bytecode=True)
        sealed = list(zip((raw for _, raw in sources), manifests))
        sealed += [(wrapper, row) for row in startup_members]
        for raw, row in sealed:
            fd = os.memfd_create("implementaudit-" + row["name"], os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
            descriptors.append(fd)
            view = memoryview(raw)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    _refuse("SEAL_REFUSED", "sealed source copy was incomplete")
                view = view[written:]
            os.lseek(fd, 0, os.SEEK_SET)
            fcntl.fcntl(fd, _F_ADD_SEALS, _ALL_SEALS)
            if fcntl.fcntl(fd, _F_GET_SEALS) != _ALL_SEALS:
                _refuse("SEAL_REFUSED", "kernel did not retain all four source seals")
            command += ["--perms", format(row["mode"], "04o"), "--file", str(fd), row["path"]]
        if overlay is not None:
            command += ["--remount-ro", str(overlay)]
        if canonical_run is not None:
            command += ["--perms", "0700", "--size", str(64*1024**2),
                "--tmpfs", "/__implementaudit_native_snapshot",
                "--dir", "/__implementaudit_native_snapshot/output",
                "--dir", "/__implementaudit_native_snapshot/tmp"]
        command += ["--remount-ro", "/", "--chdir", str(repository)]
        for key, value in sorted(environment.items()):
            command += ["--setenv", key, value]
        request = dict(repository=str(repository), members=manifests, bash=bash, arguments=arguments,
                       startup=startup, startup_members=startup_members, python=_PYTHON_ALIAS, host_python=python)
        if canonical_run is not None:
            request["run_root"] = str(canonical_run)
        child = _CHILD if canonical_run is None else _CANONICAL_SNAPSHOT_CHILD
        command += [_PYTHON_ALIAS, "-I", "-S", "-B", "-c", child, json.dumps(request, separators=(",", ":"))]
        for directory in directories:
            directory.verify()
        _sources(owner, sources, source_dir, before)
        captured = _capture(command, repository=repository, environment=environment,
                            descriptors=tuple(descriptors + list(bindings.values())),
                            maximum_stdout=_MAX_STDOUT if canonical_run is None else 32*1024**2)
        status, stdout, stderr = captured
        first, separator, owner_stderr = stderr.partition(b"\n")
        if not separator or not first.startswith(_MARKER) or _MARKER in owner_stderr:
            _refuse("NAMESPACE_REFUSED", "no unique completed mounted-source observation")
        observation = json.loads(first[len(_MARKER):].decode("utf-8", "strict"))
        expected = dict(repository=str(repository), members=[dict(row, links=1, readonly=True) for row in manifests],
                        startup=startup, startup_members=[dict(row, links=1, readonly=True) for row in startup_members])
        if observation != expected:
            _refuse("OBSERVATION_REFUSED", "child read a different source closure or cwd")
        for fd in descriptors:
            if fcntl.fcntl(fd, _F_GET_SEALS) != _ALL_SEALS:
                _refuse("SEAL_REFUSED", "source seal changed during execution")
        _sources(owner, sources, source_dir, before)
        for directory in directories:
            directory.verify()
        closure = dict(schema="implementaudit.continuity-source-closure.v2", repository=str(repository),
                       members=[dict(row, seals=_ALL_SEALS) for row in observation["members"]],
                       startup=observation["startup"])
        result = dict(returncode=status, stdout=stdout, stderr=owner_stderr,
                      transport_stderr=first + b"\n", closure=closure)
        if canonical_run is not None:
            result["closure"]["operation"] = "CANONICAL_NATIVE_SNAPSHOT_V1"
    except ContinuityTransportError as exc:
        if captured[0] is not None:
            exc.returncode, exc.stdout, exc.stderr = captured
        raise
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as exc:
        raise ContinuityTransportError("CONTINUITY_TRANSPORT_CUSTODY_REFUSED", str(exc),
                         returncode=captured[0], stdout=captured[1], stderr=captured[2]) from exc
    finally:
        for fd in reversed(descriptors):
            os.close(fd)
        for directory in reversed(directories):
            directory.close()
    return result


if __name__ == "__main__":
    raise SystemExit("repository-internal API only; no public JSON/native-authority input")


# Reuse the byte-identical existing mounted-source verification prefix. No
# target-supplied program or command enters this separate fixed reader operation.
_CANONICAL_READER_BODY = "\nimport base64,types\nreader_row=next(r for r in request['members'] if r['name']=='read-canonical-pair.py')\nreader_raw=pathlib.Path(reader_row['path']).read_bytes()\nreader=types.ModuleType('_captured_original14_reader')\nreader.__file__=reader_row['path']\nexec(compile(reader_raw,reader.__file__,'exec'),reader.__dict__)\n# Charge every unique acquired owner file to the existing64MiB read budget.\n# Repeated closing reads are not new retained buffers; changed values refuse.\nseen={}\noriginal_read=reader.read_path\noriginal_owner=reader.owner\n\ndef charge(key,raw):\n    if len(raw)>16*1024**2:raise RuntimeError('canonical read file bound exceeded')\n    value=(len(raw),hashlib.sha256(raw).hexdigest())\n    if key in seen and seen[key]!=value:raise RuntimeError('canonical source changed during snapshot')\n    seen[key]=value\n    if len(seen)>4096 or sum(v[0] for v in seen.values())>64*1024**2:\n        raise RuntimeError('canonical aggregate read bound exceeded')\n    return raw\n\ndef bounded_read(path):return charge(str(path),original_read(path))\ndef bounded_owner(repo,*args):\n    result=original_owner(repo,*args)\n    if len(result.stderr)>32768:raise RuntimeError('canonical owner stderr bound exceeded')\n    charge('owner:'+repr(args),result.stdout)\n    return result\nreader.read_path=bounded_read\nreader.owner=bounded_owner\nif os.name=='nt':\n    # The reader deliberately strips caller IMPLEMENTAUDIT_* values. This fixed\n    # transport instead binds its actual isolated interpreter for nested calls;\n    # no target PATH choice or caller-supplied executable is accepted.\n    import subprocess\n    def fixed_windows_reader_call(cwd,argv):\n        environment={k:v for k,v in os.environ.items() if not k.startswith(('GIT_','IMPLEMENTAUDIT_'))}\n        environment.update(PYTHONDONTWRITEBYTECODE='1',LC_ALL='C',IMPLEMENTAUDIT_PYTHON=sys.executable.replace('\\\\','/'))\n        if argv[0] in ('git','bash'):\n            root=pathlib.Path(r'C:\\Program Files\\Git')\n            direct=root/'mingw64/bin/git.exe'\n            executable=(direct if direct.is_file() and not direct.is_symlink() else root/'cmd/git.exe') if argv[0]=='git' else root/'bin/bash.exe'\n            argv=[str(executable),*(['-c','core.longpaths=true'] if argv[0]=='git' else []),*argv[1:]]\n        return subprocess.run(argv,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=environment)\n    reader.call=fixed_windows_reader_call\noriginal_write=reader.write_snapshot\ndef bounded_write(fd,files):\n    if len(files)>4096 or sum(len(raw) for raw in files.values())>64*1024**2 or any(len(raw)>16*1024**2 for raw in files.values()):\n        raise RuntimeError('canonical temporary snapshot byte/entry bound exceeded')\n    return original_write(fd,files)\nreader.write_snapshot=bounded_write\noutput=pathlib.Path(request.get('output','/__implementaudit_native_snapshot/output'))\nif request.get('windows_snapshot_session'):\n    # One actual opening snapshot is retained by the parent across consumer use.\n    # Closing verifies that SAME snapshot through the original reader, rather\n    # than needlessly re-materializing and verifying a fresh one each call.\n    status=reader.materialize_pair(request['run_root'],str(output),native_guards=True,\n                                  verify_current=bool(request['verify_only']))\n    if status!=0:raise RuntimeError('canonical current/closing source verification refused')\nelse:\n    status=reader.materialize_pair(request['run_root'],str(output),native_guards=True)\n    if status!=0:raise RuntimeError('canonical current source unavailable; retired-root fallback forbidden')\n    if reader.materialize_pair(request['run_root'],str(output),native_guards=True,verify_current=True)!=0:\n        raise RuntimeError('canonical closing source verification refused')\nfiles={}\nused=0\nroot=output/'native-records'\nfor path in sorted(root.rglob('*')):\n    if not path.is_file():continue\n    relative=path.relative_to(root).as_posix()\n    parts=pathlib.PurePosixPath(relative).parts\n    native=(relative in ('STATE.md','ROADMAP.md') or\n            parts[0] in ('plans','phases','tasks') and relative.endswith('.md'))\n    if not native and relative!='WORK_GRAPH.json':continue\n    raw=reader.read_path(path)\n    if native and len(raw)>256*1024:raise RuntimeError('native source file bound exceeded')\n    if relative=='WORK_GRAPH.json' and len(raw)>16*1024**2:\n        raise RuntimeError('canonical WORK_GRAPH file bound exceeded')\n    if native:\n        used+=len(raw)\n        if used>4*1024**2 or len([n for n in files if n!='WORK_GRAPH.json'])>=256:\n            raise RuntimeError('native source population/byte bound exceeded')\n    files[relative]=base64.b64encode(raw).decode('ascii')\nif not {'STATE.md','ROADMAP.md','WORK_GRAPH.json'}<=set(files):\n    raise RuntimeError('canonical native source population incomplete')\nresolution=reader.read_path(output/'resolution.json')\nif len(resolution)>8192:raise RuntimeError('canonical resolution bound exceeded')\nencoded=json.dumps(dict(schema='implementaudit.canonical-native-source-snapshot.v1',\n    files=files,resolution=base64.b64encode(resolution).decode('ascii')),\n    sort_keys=True,separators=(',',':')).encode('ascii')\nif len(encoded)>32*1024**2:raise RuntimeError('canonical response bound exceeded')\nif request.get('response'):\n    with open(request['response'],'xb') as response:response.write(encoded)\n    print(json.dumps(dict(schema='implementaudit.canonical-snapshot-return.v1',bytes=len(encoded),sha256=hashlib.sha256(encoded).hexdigest()),sort_keys=True,separators=(',',':')))\nelse:print(encoded.decode('ascii'))\n"
_CANONICAL_SNAPSHOT_CHILD = _CHILD.rsplit("\nos.execv(",1)[0] + _CANONICAL_READER_BODY


def call_canonical_native_snapshot_v1(owner, *, repository, run_root, sources, route=None):
    """Read the existing reader's current original14 views, never mint authority.

    All previous readonly calls retain their exact argv/startup/output contract.
    This separate fixed operation permits no arbitrary reader flags or commands.
    Returned data remains provisional until the enclosing compiler closes use.
    """
    profile=_source_profile(sources)
    if not _typed_budget(profile) and (len(profile)!=8 or profile[-1][0]!='read-canonical-pair.py' or
            tuple(row[0] for row in profile)!=('claim-run.sh','validate-run-root.sh',
              'claim-run-rotation.py','rotate-canonical-state.py','canonical_hot_projection.py',
              'canonical_custody.py','canonical_rotation_inputs.py','read-canonical-pair.py')):
        _refuse('SOURCE_REFUSED','canonical native read requires its complete eight-source owner')
    repository=_path(repository);run_root=_path(run_root)
    if not run_root.is_relative_to(repository) or run_root==repository:
        _refuse('REPOSITORY_REFUSED','canonical run root is outside the bound repository')
    # Do not remove or reinterpret the separately qualified Windows custody gate.
    # Unsupported canonical-source execution refuses instead of using retired data.
    if os.name=='nt':
        return _call_windows_canonical_snapshot_v1(owner,route,repository,run_root,sources)
    return _call_posix_v1(owner,repository=str(repository),sources=sources,canonical_run=run_root)


@contextlib.contextmanager
def canonical_snapshot_source_context_v1(owner, *, repository, run_root, sources, route=None):
    """Hold the already selected source identities across consumer use."""
    if os.name=='nt':
        session={}
        try:
            try:
                with _windows_held_source_context_v1(owner,sources):
                    yield lambda:_call_windows_canonical_snapshot_v1(owner,route,_path(repository),_path(run_root),sources,session=session)
            finally:
                if session:_close_windows_snapshot_session_v1(owner,session)
        except (OSError,owner.OperationalEvidenceError,subprocess.SubprocessError) as exc:
            raise ContinuityTransportError('CONTINUITY_TRANSPORT_CUSTODY_REFUSED',str(exc)) from exc
        return
    source_dir=_path(str(Path(__file__).absolute().parents[1]/'skills/implementaudit/scripts'))
    held=_Directory(source_dir)
    try:
        before,_=_sources(owner,sources,source_dir)
        def read():
            held.verify();_sources(owner,sources,source_dir,before)
            result=call_canonical_native_snapshot_v1(owner,repository=repository,
                run_root=run_root,sources=sources,route=route)
            _sources(owner,sources,source_dir,before);held.verify()
            return result
        yield read
        _sources(owner,sources,source_dir,before);held.verify()
    finally:held.close()


_WINDOWS_CANONICAL_PREFIX = r"""
import sys,os,json,pathlib,hashlib,stat
request=json.loads(sys.argv[1])
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('canonical Windows startup differs')
if pathlib.Path.cwd()!=pathlib.Path(request['repository']):raise RuntimeError('canonical Windows cwd differs')
for row in request['members']:
    path=pathlib.Path(row['path']);before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or getattr(before,'st_file_attributes',0)&0x400:
        raise RuntimeError('canonical Windows source type/alias differs')
    raw=path.read_bytes();after=path.lstat()
    stamp=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_size,v.st_mtime_ns,v.st_ctime_ns)
    if stamp(before)!=stamp(after) or len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:
        raise RuntimeError('canonical Windows held source differs')
"""

@contextlib.contextmanager
def _windows_held_source_context_v1(owner,sources,*,closed=False):
    profile=_source_profile(sources)
    if os.name!='nt' or (len(profile)!=8 and not _typed_budget(profile)):
        _refuse('UNSUPPORTED_HOST','NTFS canonical source hold requires eight selected Windows sources')
    raw_by_name={Path(path).name:raw for path,raw in sources}
    source_dir=_path(sources[0][0]).parent
    custody=owner._native_module_from_bytes(raw_by_name['canonical_custody.py'],source_dir/'canonical_custody.py',
        '_canonical_snapshot_windows_custody','$native.canonical.source_hold')
    with contextlib.ExitStack() as stack:
        directory=stack.enter_context(custody.Directory(source_dir));held=[]
        names={row[0] for row in profile}
        if closed and set(directory.names())!=names:_refuse('SOURCE_CHANGED','private Windows source population differs')
        for (path,raw),row in zip(sources,profile):
            if _path(path)!=source_dir/row[0] or len(raw)!=row[1] or hashlib.sha256(raw).hexdigest()!=row[2]:
                _refuse('SOURCE_REFUSED','canonical Windows sibling source differs')
            item=stack.enter_context(custody.File(directory,row[0],maximum=len(raw)))
            if item.read()!=raw:_refuse('SOURCE_CHANGED','canonical Windows captured bytes differ')
            held.append((item,raw))
        yield
        if closed and set(directory.names())!=names:_refuse('SOURCE_CHANGED','private Windows source population changed')
        for item,raw in held:
            item.verify()
            if item.read()!=raw:_refuse('SOURCE_CHANGED','canonical Windows source changed before close')


def _close_windows_snapshot_session_v1(owner,session):
    import tempfile,shutil
    root=session['root']
    info=root.lstat()
    if (root.parent.resolve()!=Path(tempfile.gettempdir()).resolve() or
            not root.name.startswith('implementaudit-canonical-source-') or
            (info.st_dev,info.st_ino)!=session['root_identity'] or
            not stat.S_ISDIR(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400):
        _refuse('CLEANUP_REFUSED','canonical private output root changed; residue='+str(root))
    if session.get('hold') is not None:session['hold'].__exit__(None,None,None)
    if session['code'].exists():owner._native_cleanup_private_closure(session['code'],session['expected'])
    shutil.rmtree(root)


def _call_windows_canonical_snapshot_v1(owner,route,repository,run_root,sources,*,session=None):
    import tempfile
    if os.name!='nt' or route is None:
        _refuse('UNSUPPORTED_HOST','canonical Windows read requires its existing held-source host route')
    local=session is None
    if local:session={}
    raw_by_name={Path(path).name:raw for path,raw in sources}
    custody=owner._native_module_from_bytes(raw_by_name['canonical_custody.py'],
        _path(sources[0][0]).parent/'canonical_custody.py','_canonical_snapshot_private_custody','$native.canonical.private')
    if not session:
        root=Path(tempfile.mkdtemp(prefix='implementaudit-canonical-source-'))
        info=root.lstat();code=root/'source';view=root/'view';scratch=root/'tmp';expected=[]
        # Register ownership before any fallible setup. A partial or changed
        # source refuses cleanup with its original residue rather than vanishing.
        session.update(root=root,root_identity=(info.st_dev,info.st_ino),code=code,view=view,
                       scratch=scratch,expected=expected,hold=None,reads=0)
        try:
            code.mkdir();view.mkdir();scratch.mkdir()
            for name,raw in raw_by_name.items():
                target=code/name
                with target.open('xb') as out:out.write(raw)
                expected.append((target,raw))
            hold=_windows_held_source_context_v1(owner,tuple((str(path),raw) for path,raw in expected),closed=True)
            hold.__enter__();session['hold']=hold
        except BaseException:
            if local:_close_windows_snapshot_session_v1(owner,session)
            raise
    root,view,scratch=session['root'],session['view'],session['scratch']
    try:
        environment=owner._native_child_environment(route)
        environment['IMPLEMENTAUDIT_PYTHON']=_windows_parent_python_v1(repository)
        environment['PATH']=str(Path(sys.executable).resolve().parent)+os.pathsep+environment.get('PATH','')
        environment.update(GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',
            GIT_CONFIG_SYSTEM=os.devnull,TMP=str(scratch),TEMP=str(scratch),TMPDIR=str(scratch))
        config={'core.fsmonitor':'false','core.hooksPath':os.devnull,'protocol.allow':'never',
            'protocol.ext.allow':'never','credential.helper':'','core.sshCommand':'',
            'submodule.recurse':'false','core.longpaths':'true'}
        environment['GIT_CONFIG_COUNT']=str(len(config))
        for i,(key,value) in enumerate(config.items()):
            environment['GIT_CONFIG_KEY_'+str(i)]=key;environment['GIT_CONFIG_VALUE_'+str(i)]=value
        if session['reads']>=2:_refuse('OUTPUT_BOUND','canonical snapshot consumption already closed')
        response=root/('snapshot-'+str(session['reads'])+'.json')
        members=[dict(name=path.name,path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for path,raw in session['expected']]
        request=dict(repository=str(repository),run_root=str(run_root),members=members,output=str(view),response=str(response),
                     windows_snapshot_session=True,verify_only=session['reads']>0)
        result=subprocess.run([sys.executable,'-I','-S','-B','-c',_WINDOWS_CANONICAL_PREFIX+_CANONICAL_READER_BODY,
            json.dumps(request,separators=(',',':'))],cwd=repository,env=environment,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=_WINDOWS_CANONICAL_SNAPSHOT_TIMEOUT_V1,check=False)
        if result.returncode or result.stderr or len(result.stdout)>_MAX_STDOUT:
            raise ContinuityTransportError('CONTINUITY_TRANSPORT_OWNER_REFUSED','canonical Windows reader refused',
                returncode=result.returncode,stdout=result.stdout,stderr=result.stderr)
        acknowledgement=json.loads(result.stdout)
        with custody.Directory(root) as directory:
            with custody.File(directory,response.name,maximum=32*1024**2) as held:raw=held.read()
        if acknowledgement!=dict(schema='implementaudit.canonical-snapshot-return.v1',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()):
            _refuse('OBSERVATION_REFUSED','canonical Windows response identity differs')
        session['reads']+=1
        rows=[dict(name=Path(path).name,path=str(path),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                   mode=stat.S_IMODE(Path(path).lstat().st_mode),links=1,held=True) for path,data in sources]
        return dict(returncode=0,stdout=raw,stderr=b'',closure=dict(
            schema='implementaudit.continuity-windows-source-closure.v1',repository=str(repository),
            members=rows,custody='WINDOWS_HELD_FILES_V1',operation='CANONICAL_NATIVE_SNAPSHOT_V1'))
    finally:
        if local and session:_close_windows_snapshot_session_v1(owner,session)
