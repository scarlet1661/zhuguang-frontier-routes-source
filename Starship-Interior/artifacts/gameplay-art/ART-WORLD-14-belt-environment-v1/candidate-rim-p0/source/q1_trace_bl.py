# ART-WORLD-14 mouth rim (Claude, MAIN619): per-pixel trace of a mother rock FBX at the far-approach pose of the ordinary-client capture.
# For every pixel of the full 1280 x 720 frame, and of the rim rectangle (440,100)-(900,290) at 3 x 3 sub-pixels, one ray is cast against the rock
# (Blender BVH, CPU): the triangle it meets, whether that triangle is seen from its front or its back, the Lambert term of its geometric face
# normal and of its stored (interpolated) shading normal towards the star, and whether the rock itself shades that point from the star.
# The rock is traced alone: no gantry, no environment rocks, no ship. Normals of faces seen from behind are turned to the eye (two-sided material).
# Usage: run_bl.ps1 -Script q1_trace_bl.py -ScriptArgs "<rock fbx>|<out npz>"
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; FBX, OUT = A[:2]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from q1_common import *
R = Rock(FBX); cam = far_camera(); T = BVHTree.FromPolygons([tuple(map(float, v)) for v in R.V], [tuple(map(int, t)) for t in R.TRI], epsilon=0.0); f = 640 / math.tan(math.radians(cam['fov'] / 2)); eye = Vector(cam['eye']); sv = Vector(SUN)
def trace(x0, y0, w, h, ss):
    ID = np.full((h * ss, w * ss), -1, np.int32); FACE = np.zeros((h * ss, w * ss), np.float32); LF = np.zeros_like(FACE); LS = np.zeros_like(FACE); SH = np.zeros((h * ss, w * ss), bool); DEP = np.zeros_like(FACE)
    for j in range(h * ss):
        v = y0 + (j + 0.5) / ss - 360.0
        for i in range(w * ss):
            u = x0 + (i + 0.5) / ss - 640.0; d = cam['fw'] * f + cam['rt'] * u - cam['up'] * v; d = d / np.linalg.norm(d); hit = T.ray_cast(eye, Vector(d))
            if hit[0] is None: continue
            k = hit[2]; p = np.array(hit[0]); fn = R.FN[k]; fc = float(-(fn @ d)); P = R.P[k]; a0 = np.linalg.norm(np.cross(P[1] - p, P[2] - p)); a1 = np.linalg.norm(np.cross(P[2] - p, P[0] - p)); a2 = np.linalg.norm(np.cross(P[0] - p, P[1] - p)); sn = (a0 * R.CN[k, 0] + a1 * R.CN[k, 1] + a2 * R.CN[k, 2]); sn = sn / max(np.linalg.norm(sn), 1e-12)
            if fc < 0: fn = -fn; sn = -sn
            ID[j, i] = k; FACE[j, i] = fc; LF[j, i] = max(float(fn @ SUN), 0.0); LS[j, i] = max(float(sn @ SUN), 0.0); DEP[j, i] = hit[3]; SH[j, i] = T.ray_cast(Vector(p + fn * 0.05), sv, 6000.0)[0] is not None
        if j % 200 == 0: print('row', j, 'of', h * ss, flush=True)
    return ID, FACE, LF, LS, SH, DEP
full = trace(0, 0, 1280, 720, 1); crop = trace(440, 100, 460, 190, 3)
np.savez_compressed(OUT, fid=full[0], fface=full[1], flf=full[2], fls=full[3], fsh=full[4], fdep=full[5], cid=crop[0], cface=crop[1], clf=crop[2], cls=crop[3], csh=crop[4], cdep=crop[5], cropRect=np.array([440, 100, 900, 290]), ss=np.array([3]))
print('Q1_TRACE_DONE', os.path.basename(FBX), 'hit share full', round(float((full[0] >= 0).mean()), 3))
