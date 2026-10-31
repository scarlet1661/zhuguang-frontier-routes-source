# ART-GP-010-P1-A socket fix (Claude): proves the updated k01p1_build.py reproduces the delivery - its 18 FBX compared in canonical form
# (k01p1_fbxcanon.py, IDs and timestamps dropped) with the frozen staging-p1-material files (17 must be identical) and with the fixed
# SM_K01Def_barrels_LOD0.fbx (identical). Exits 1 on any difference.
# Usage: python k01p1_rebuild_equiv.py <source dir> <rebuild work dir> <frozen staging-p1-material> <fixed barrels LOD0 fbx> <report json>
import sys, os, json, glob, hashlib
SRC, RB, P1, FIXED, OUT = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01p1_fbxcanon as C


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


rows = {}
for f in sorted(glob.glob(os.path.join(RB, 'fbx', '*.fbx'))):
    n = os.path.basename(f); ref = FIXED if n == 'SM_K01Def_barrels_LOD0.fbx' else os.path.join(P1, 'fbx', n)
    d = C.diff(C.canon(ref), C.canon(f))
    rows[n] = {'comparedWith': 'fixed' if ref == FIXED else 'frozen P1', 'referenceSha256': sha(ref), 'differences': d[:10], 'identical': not d}
ok = len(rows) == 18 and all(r['identical'] for r in rows.values())
json.dump({'what': 'updated k01p1_build.py rebuilt into a scratch work dir; canonical FBX content (IDs / timestamps dropped) compared',
           'frozenP1Sums': sha(os.path.join(P1, 'SHA256SUMS.txt')), 'fixedSha256': sha(FIXED), 'files': rows, 'allIdentical': ok},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01P1_REBUILD_EQUIV', 'files', len(rows), 'identical', sum(r['identical'] for r in rows.values()), flush=True)
sys.exit(0 if ok else 1)
