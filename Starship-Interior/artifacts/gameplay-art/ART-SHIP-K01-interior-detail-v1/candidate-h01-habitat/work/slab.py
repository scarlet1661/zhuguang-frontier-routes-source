import json, sys
from pathlib import Path
rep = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
def show(b):
    lo, hi = b["manifestBoundsMin"], b["manifestBoundsMax"]
    print("%-15s %-30s x %7.1f %7.1f  y %7.1f %7.1f  z %6.1f %6.1f t%5d %s" % (b["id"], b["name"][:30], lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], b["triangles"], b["collection"][:20]))
print("== reaching ceiling slab z 252..255 inside room")
for b in sorted(rep["boxes"], key=lambda b: b["manifestBoundsMin"][0]):
    lo, hi = b["manifestBoundsMin"], b["manifestBoundsMax"]
    if hi[2] >= 252 and lo[2] < 254.95 and hi[0] > -146 and lo[0] < 411 and hi[1] > -298 and lo[1] < 298 and (hi[0]-lo[0]) < 900: show(b)
print("== floor level objects z -2..3 inside room")
for b in sorted(rep["boxes"], key=lambda b: b["manifestBoundsMin"][0]):
    lo, hi = b["manifestBoundsMin"], b["manifestBoundsMax"]
    if hi[2] >= 0.5 and lo[2] < 3.0 and hi[0] > -300 and lo[0] < 470 and hi[1] > -330 and lo[1] < 330 and (hi[0]-lo[0]) < 900: show(b)