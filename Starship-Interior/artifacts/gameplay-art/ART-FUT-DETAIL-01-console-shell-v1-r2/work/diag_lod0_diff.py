import sys, numpy as np
r1, r2 = sys.argv[1], sys.argv[2]; sys.path.insert(0, r2 + r"\source"); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
def tris(p): m = model_mesh(p, "SM_ConsoleShell_B_LOD0"); V = np.array(m["vertices"]); return {frozenset(tuple(V[i]) for i in t): V[t] for t in m["polygons"]}
A, B = tris(r1 + r"\fbx\SM_ConsoleShell_B_LOD0.fbx"), tris(r2 + r"\work\out\final1\fbx\SM_ConsoleShell_B_LOD0.fbx")
oa, ob = [A[k] for k in set(A) - set(B)], [B[k] for k in set(B) - set(A)]
area = lambda L: sum(np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / 2 for t in L) * 1e6
va = {tuple(p) for t in oa for p in t}; vb = {tuple(p) for t in ob for p in t}
print("only-r1", len(oa), "area mm2", round(area(oa), 6), "| only-r2", len(ob), "area mm2", round(area(ob), 6), "| same vertex set", va == vb, len(va))
for t in oa: print("  r1", (t.mean(0) * [100, -100, 100]).round(3), "area", round(float(np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / 2 * 1e6), 4))
for t in ob: print("  r2", (t.mean(0) * [100, -100, 100]).round(3), "area", round(float(np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / 2 * 1e6), 4))
