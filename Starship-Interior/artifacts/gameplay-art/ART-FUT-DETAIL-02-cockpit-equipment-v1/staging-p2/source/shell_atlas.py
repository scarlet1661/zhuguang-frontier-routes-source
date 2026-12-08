# ART-FUT-DETAIL-02 display shells (Claude): compose a new full version of atlas A. The half of the earlier, frozen batch is copied byte for
# byte from its delivered PNGs (decoded 8-bit arrays, never re-baked or re-encoded through a float pipeline); the batch half comes from
# shell_bake.py. After writing, every map is decoded again and compared per channel: the kept half must be identical to the frozen file
# texel for texel (count of differing values, MD5 of the half's bytes on both sides), the new half identical to the bake.
# Usage: python shell_atlas.py <frozen textures dir> <bakehalf dir> <out textures dir> <P2> <proof json>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
BASE, HALFD, OUT, BATCH, PROOF = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
C0 = {"P2": 1024}[BATCH]; KEEP = slice(0, 1024)               # P2 takes u 0.5 .. 1 (columns 1024..2047); P1's half u 0 .. 0.5 is kept
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
REP = {"batch": BATCH, "keptHalf": "columns 0..1023 (u 0 .. 0.5) from the frozen atlas", "newHalf": "columns 1024..2047 (u 0.5 .. 1) from shell_bake.py", "maps": {}}; ok = True
for k in ("BaseColor", "Normal", "ORM"):
    n = "T_K01_EquipA_%s.png" % k; b, h = Image.open(os.path.join(BASE, n)), Image.open(os.path.join(HALFD, n))
    if b.mode != h.mode or b.size != h.size: h = h.convert(b.mode)
    A, H = np.array(b), np.array(h); out = A.copy(); out[:, C0:] = H[:, C0:]
    Image.fromarray(out, mode=b.mode).save(os.path.join(OUT, n))
    W = np.array(Image.open(os.path.join(OUT, n)))           # decode what was written, compare per channel
    keep_diff = int((W[:, KEEP] != A[:, KEEP]).sum()); new_diff = int((W[:, C0:] != H[:, C0:]).sum())
    md5 = lambda x: hashlib.md5(np.ascontiguousarray(x).tobytes()).hexdigest()
    REP["maps"][n] = {"mode": b.mode, "size": list(b.size), "frozenFileSha256": sha(os.path.join(BASE, n)), "newFileSha256": sha(os.path.join(OUT, n)),
                      "keptHalfDifferingValues": keep_diff, "keptHalfMd5Frozen": md5(A[:, KEEP]), "keptHalfMd5New": md5(W[:, KEEP]),
                      "newHalfDifferingValuesVsBake": new_diff, "perChannelKeptHalfMaxAbsDiff": [int(np.abs(W[:, KEEP][..., c].astype(int) - A[:, KEEP][..., c].astype(int)).max()) for c in range(A.shape[2])]}
    ok &= keep_diff == 0 and new_diff == 0 and REP["maps"][n]["keptHalfMd5Frozen"] == REP["maps"][n]["keptHalfMd5New"]
    print(n, REP["maps"][n]["mode"], "kept-half differing values", keep_diff, "new-half vs bake", new_diff, flush=True)
REP["pass"] = bool(ok); json.dump(REP, open(PROOF, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("ATLAS", "PASS" if ok else "FAIL")
if not ok: sys.exit(1)
