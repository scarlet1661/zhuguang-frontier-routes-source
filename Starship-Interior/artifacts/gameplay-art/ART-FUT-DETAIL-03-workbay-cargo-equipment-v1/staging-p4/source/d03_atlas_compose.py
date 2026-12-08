# ART-FUT-DETAIL-03 (Claude): compose the shared atlas WorkbayB from the P3 bake (left region) and the P4 bake (right region), split at the
# middle of the 0.02 gap between the two UV regions (d03_groups.py UVREG). Before: each bake's non-neutral texels must stay on its own
# side. Proof (as ART-FUT-DETAIL-02 shell_atlas.py): per map and channel, the composed left region equals the P3 bake and the right region
# equals the P4 bake exactly (0 differing values), with MD5s of both regions. The per-group bakes are moved to final/bakehalf; the composed
# maps are written to both runs' final/textures (byte-identical files). Plain Python (PIL + numpy), no Blender.
# Usage: python d03_atlas_compose.py <P3 run dir> <P4 run dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
R3, R4 = sys.argv[1:3]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from d03_groups import GROUPS, TAG_TO_GROUP
u3 = GROUPS[TAG_TO_GROUP["P3"]]["UVREG"]; u4 = GROUPS[TAG_TO_GROUP["P4"]]["UVREG"]
PROOF = {"split": None, "maps": {}}
for k in ("BaseColor", "Normal", "ORM"):
    f = "T_D03_WorkbayB_%s.png" % k; a = Image.open(os.path.join(R3, "final", "textures", f)); b = Image.open(os.path.join(R4, "final", "textures", f))
    if a.size != b.size or a.mode != b.mode: raise SystemExit("%s: size / mode differ %s %s" % (f, (a.size, a.mode), (b.size, b.mode)))
    A, Bm = np.array(a), np.array(b); W = A.shape[1]; c = int(round((u3[1] + u4[0]) / 2 * W)); PROOF["split"] = {"column": c, "width": W, "p3Region": u3, "p4Region": u4}
    def used_cols(X, ref):                                  # columns holding anything other than the bake's neutral fill (read from the far edge column)
        n = X[0, ref, :3]
        if not (X[:, ref, :3] == n).all(): raise SystemExit("%s: edge column %d is not a uniform neutral fill" % (f, ref))
        return np.where((X[..., :3] != n).any(axis=(0, 2)))[0]
    ca, cb = used_cols(A, W - 1), used_cols(Bm, 0)
    if (len(ca) and ca.max() >= c) or (len(cb) and cb.min() < c): raise SystemExit("%s: a bake crosses the split column %d (P3 up to %s, P4 from %s)" % (f, c, ca.max() if len(ca) else None, cb.min() if len(cb) else None))
    C = Bm.copy(); C[:, :c] = A[:, :c]
    PROOF["maps"][k] = {"mode": a.mode, "p3UsedColumns": [int(ca.min()), int(ca.max())] if len(ca) else None, "p4UsedColumns": [int(cb.min()), int(cb.max())] if len(cb) else None,
                        "leftDifferingValuesVsP3": int((C[:, :c] != A[:, :c]).sum()), "rightDifferingValuesVsP4": int((C[:, c:] != Bm[:, c:]).sum()),
                        "md5LeftComposed": hashlib.md5(C[:, :c].tobytes()).hexdigest(), "md5LeftP3": hashlib.md5(A[:, :c].tobytes()).hexdigest(),
                        "md5RightComposed": hashlib.md5(C[:, c:].tobytes()).hexdigest(), "md5RightP4": hashlib.md5(Bm[:, c:].tobytes()).hexdigest()}
    for R in (R3, R4):
        os.makedirs(os.path.join(R, "final", "bakehalf"), exist_ok=True); shutil.move(os.path.join(R, "final", "textures", f), os.path.join(R, "final", "bakehalf", f))
    Image.fromarray(C, a.mode).save(os.path.join(R3, "final", "textures", f)); shutil.copy2(os.path.join(R3, "final", "textures", f), os.path.join(R4, "final", "textures", f))
    back = np.array(Image.open(os.path.join(R4, "final", "textures", f))); PROOF["maps"][k]["writtenFileEqualsComposed"] = bool((back == C).all())
    PROOF["maps"][k]["sha256"] = hashlib.sha256(open(os.path.join(R3, "final", "textures", f), "rb").read()).hexdigest()
    print("ATLAS_B", k, PROOF["maps"][k]["leftDifferingValuesVsP3"], PROOF["maps"][k]["rightDifferingValuesVsP4"], PROOF["maps"][k]["writtenFileEqualsComposed"], flush=True)
ok = all(v["leftDifferingValuesVsP3"] == 0 and v["rightDifferingValuesVsP4"] == 0 and v["writtenFileEqualsComposed"] and v["md5LeftComposed"] == v["md5LeftP3"] and v["md5RightComposed"] == v["md5RightP4"] for v in PROOF["maps"].values())
PROOF["pass"] = ok
for R in (R3, R4): json.dump(PROOF, open(os.path.join(R, "final", "data", "atlas-proof.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("D03_ATLAS_COMPOSE", "PASS" if ok else "FAIL")
if not ok: sys.exit(1)
