#!/usr/bin/env python3
"""The old v2 selected-dictionary fallback is retired in this scientific subject.
Use methods/receiving_registry.py --core <scientific-core> --output <receipt>.
The exact former author generator remains in the unchanged v2 dependency.
"""
import runpy,sys
from pathlib import Path
core=Path(__file__).resolve().parents[2]
runpy.run_path(str(core/'methods/receiving_registry.py'),run_name='__main__')
