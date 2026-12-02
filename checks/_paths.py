"""Lets the programs in formulas/, gpu/, checks/ and tools/ find each other.

Each code folder holds an identical copy of this file. `import _paths` puts every code folder
(and panel/, once it exists) on Python's search path, so `import gpu_ntt as gn` works from any
folder, and sets ROOT to the project folder, the one that holds results/, report/ and research/.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = ("formulas", "gpu", "checks", "tools", "panel")

_at = 1                                       # just after the program's own folder, as the top folder was before
for _name in FOLDERS:
    _dir = os.path.join(ROOT, _name)
    if os.path.isdir(_dir) and _dir not in sys.path:
        sys.path.insert(_at, _dir)
        _at += 1
