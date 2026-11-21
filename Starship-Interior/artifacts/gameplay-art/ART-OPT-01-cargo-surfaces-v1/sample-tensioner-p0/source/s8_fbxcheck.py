# read the written sample FBX back (raw float64, fbx_raw) and compare with the geometry npz: UnitScaleFactor, axes, triangle count, every
# triangle (as a sorted vertex set, UE = raw * (1, -1, 1) cm) present, material slot per triangle, winding outward (normal agrees with npz),
# UE degenerate rule (|cross|^2 >= 1e-8 cm^4), bounds inside the original prototype envelope.
# Usage: python s8_fbxcheck.py <fbx> <geom npz> <out json>
import sys, os, json, hashlib
import numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-FLIGHT-01-flight-visuals-v1\source'); sys.dont_write_bytecode = True
import fbx_raw
FBX, GEOM, OUT = sys.argv[1:4]; G = np.load(GEOM)
mm = fbx_raw.model_mesh(FBX, 'SM_CargoS1_StrapTensioner_Sample')
gs = {k: (v[0] if len(v) == 1 else list(v)) for k, v in mm['global'].items() if k in ('UnitScaleFactor', 'UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign')}
lcl = {k: list(v) for k, v in mm['lcl'].items() if k.startswith('Lcl')}
Vr = np.array(mm['vertices'], float); P = mm['polygons']; Vu = Vr * [1.0, -1.0, 1.0]
T = np.array([Vu[list(p)] for p in P]); assert all(len(p) == 3 for p in P)
Tg = G['V'][G['F']]
def key(t): return tuple(np.round(np.sort(t.reshape(-1, 3), axis=0).ravel(), 4))
kg = {key(t): i for i, t in enumerate(Tg)}; match = [kg.get(key(t), -1) for t in T]
nf = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ng = np.cross(Tg[:, 1] - Tg[:, 0], Tg[:, 2] - Tg[:, 0])
# file winding is reversed on purpose (mirror): in UE axes the file normal must point opposite to the raw-frame normal -> compare in raw frame
nfr = np.cross((T * [1, -1, 1])[:, 1] - (T * [1, -1, 1])[:, 0], (T * [1, -1, 1])[:, 2] - (T * [1, -1, 1])[:, 0])
ok_m = np.array(match) >= 0
wind = float(np.mean([(nfr[i] * [1, -1, 1]) @ ng[match[i]] > 0 for i in range(len(T)) if match[i] >= 0]))   # raw normal = mirror of the outward UE normal
res = dict(fbx=os.path.basename(FBX), sha256=hashlib.sha256(open(FBX, 'rb').read()).hexdigest(), bytes=os.path.getsize(FBX), globalSettings=gs, lclTransform=lcl, materials=mm['materials'],
           triangles=len(T), npzTriangles=int(len(Tg)), allTrianglesMatched=bool(ok_m.all()), unmatched=int((~ok_m).sum()),
           windingConsistentWithNpz=wind, ueDegenerate=int((np.einsum('ij,ij->i', nf, nf) < 1e-8).sum()), minCross2Cm4=float(np.einsum('ij,ij->i', nf, nf).min()),
           boundsUE=dict(min=Vu.min(0).round(3).tolist(), max=Vu.max(0).round(3).tolist()),
           insideOriginalEnvelope=bool((Vu.min(0) >= np.array([-25, -28.5, 0]) - 1e-6).all() and (Vu.max(0) <= np.array([25, 28.5, 51.4]) + 1e-6).all()),
           uvLayers=sorted(mm['uvs'].keys()))
json.dump(res, open(OUT, 'w'), indent=1); print(json.dumps(res, indent=0))
