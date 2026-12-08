# ART-GP-006 MAIN-175 marker slot patch (Claude): the review OBJ is built from the r4 review OBJ itself - every "v" and "f" line is
# copied unchanged (the r4 lines come from the float64 build; re-printing the float32 vertices stored in the .blend would move the 6th
# decimal), and only "usemtl" lines are inserted. A triangle's slot follows the FBX: r4 triangles are the fan of each polygon in file
# order (2 per quad), so triangle i belongs to polygon i // 2 whose material index is read from data/slot-assignment.json; the slot
# is cross-checked by geometry (guide strips |site y| 47.9..48.5, boards 51.8..52.6).
# Usage: python obj_from_r4.py <r4 obj> <slot-assignment.json> <out obj>
import sys, json
R4, SA, OUT = sys.argv[1:4]
L = open(R4, encoding="utf-8").read().splitlines(); idx = json.load(open(SA, encoding="utf-8"))["polygonMaterialIndex"]
V = [tuple(map(float, l.split()[1:4])) for l in L if l.startswith("v ")]; F = [l for l in L if l.startswith("f ")]
assert len(F) == 2 * len(idx) == 72, (len(F), len(idx))
names = ["MI_AGP006_Berth07Green", "MI_AGP006_Berth07Guide"]; out = [L[0] + "; MAIN-175 slot patch: usemtl = FBX material slot, v / f lines identical to r4"]
out += [l for l in L[1:] if l.startswith("v ")]; cur = None; per = [0, 0]
for i, fl in enumerate(F):
    s = idx[i // 2]; ids = [int(x) - 1 for x in fl.split()[1:4]]; ay = abs(sum(V[k][1] for k in ids) / 3)
    assert (s == 1 and 47.9 - 1e-6 <= ay <= 48.5 + 1e-6) or (s == 0 and 51.8 - 1e-6 <= ay <= 52.6 + 1e-6), (i, s, ay)
    if s != cur: out.append("usemtl " + names[s]); cur = s
    out.append(fl); per[s] += 1
open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n"); print("OBJ_OK", dict(zip(names, per)))
