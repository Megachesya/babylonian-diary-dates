"""Rebuild the two compressed sky tables in sky/ (they are already in the package, so this is optional).

    pip install pyswisseph
    python build_sky.py [number of processes]

Takes a few minutes on four cores. pyswisseph is under the AGPL; nothing else here needs it.
"""

import os
import sys

from common import SKY

if __name__ == "__main__":
    from engine1 import sky_build as one
    from engine2 import sky_build as two

    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    os.makedirs(SKY, exist_ok=True)
    one.build(os.path.join(SKY, "engine1.xz"), procs)
    two.build(os.path.join(SKY, "engine2.xz"), procs)
    for f in sorted(os.listdir(SKY)):
        print(f, os.path.getsize(os.path.join(SKY, f)), "bytes")
