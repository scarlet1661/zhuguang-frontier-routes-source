# ART-WORLD-14 candidate-approach-scarp-p0 (Claude, MAIN610): what the approach camera gets from each part of the scarp.
# Read from the candidate FBX and data/changed-faces.json only (no render): per zone the surface area, the projected area in the 1280 x 720
# approach frame of scope.json cameras[0] (triangles facing the camera, no occlusion test), the area-weighted cosine to the sun and to the
# camera, and the depth below the source facet. Sun direction: the MAIN578 preview sun (sunSite of the render report).
# Usage: python s6_stats.py <work dir with fbx/, data/> <out json>
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
from s6_region import *
W, OUTJ = sys.argv[1:3]; A = Rock(SRC); B = Rock(os.path.join(W, 'fbx', 'SM_W14_MotherRock.fbx')); CF = json.load(open(os.path.join(W, 'data', 'changed-faces.json'), encoding='utf-8'))
SUN = np.array([0.8881948004919575, -0.17742915781858118, 0.42382648611765733]); eye, fw, rt, up, fov = camera(); f_px = 640.0 / np.tan(np.radians(fov / 2))
ordn = np.array([t['ordinal'] for t in CF['newTriangles']]); zone = np.array([t['zone'] for t in CF['newTriangles']]); srcf = np.array([t['onSourceTriangle'] for t in CF['newTriangles']])
sA = np.sign(np.cross(A.VR[A.TRI[FACES[0], 1]] - A.VR[A.TRI[FACES[0], 0]], A.VR[A.TRI[FACES[0], 2]] - A.VR[A.TRI[FACES[0], 0]]) @ A.NT[A.NI[FACES[0]]].mean(0))
def outward(R, idx):                                             # unit outward normals (site axes) and areas (m2) of triangles idx
    raw = R.VR[R.TRI[idx]]; cr = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]) * sA; a = np.linalg.norm(cr, axis=1); return sdir(cr / a[:, None]), a / 2 / 1e4
def rows(R, idx, depth=None):
    n, a = outward(R, idx); P = R.site(R.VR[R.TRI[idx]]); c = P.mean(1); px, z = project(P.reshape(-1, 3)); q = px.reshape(-1, 3, 2); pa = 0.5 * np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]))
    v = eye - c; v /= np.linalg.norm(v, axis=1)[:, None]; vis = np.einsum('ij,ij->i', n, v); lam = np.einsum('ij,j->i', n, SUN)
    def one(m):
        r = {'triangles': int(m.sum()), 'surfaceM2': round(float(a[m].sum()), 1), 'projectedPxFacingTheCamera': int(round(float(pa[m & (vis > 0)].sum()))), 'cosToSunAreaMean': round(float((lam[m] * a[m]).sum() / a[m].sum()), 3), 'cosToCameraAreaMean': round(float((vis[m] * a[m]).sum() / a[m].sum()), 3),
             'screenBox': [[round(float(q[m][..., 0].min()), 1), round(float(q[m][..., 1].min()), 1)], [round(float(q[m][..., 0].max()), 1), round(float(q[m][..., 1].max()), 1)]]}
        if depth is not None: r['depthBelowSourceFacetM'] = {'max': round(float(depth[m].max()), 2), 'areaMean': round(float((depth[m].mean(1) * a[m]).sum() / a[m].sum()), 2)}
        return r
    return one, z
SA = A.site(A.VR[A.TRI[srcf]]); nS, _ = outward(A, srcf); depth = -np.einsum('tcj,tj->tc', B.site(B.VR[B.TRI[ordn]]) - SA[:, :1], nS)
oneB, zB = rows(B, ordn, depth); oneA, zA = rows(A, np.array(FACES))
REP = {'task': 'MAIN610', 'camera': 'Scarp610/scope.json cameras[0] (near-exterior), 1280 x 720, horizontal FOV %g' % fov, 'candidateSha256': sha(os.path.join(W, 'fbx', 'SM_W14_MotherRock.fbx')),
       'distanceToTheRegionM': [round(float(zB.min()), 1), round(float(zB.max()), 1)], 'pixelsPerMetreAcrossTheView': [round(float(f_px / zB.max()), 2), round(float(f_px / zB.min()), 2)],
       'sunInCameraAxes': {'right': round(float(SUN @ rt), 3), 'up': round(float(SUN @ up), 3), 'towardTheCamera': round(float(-SUN @ fw), 3), 'angleBetweenSunAndViewAxisDeg': round(float(np.degrees(np.arccos(-SUN @ fw))), 1)},
       'shadowLengthPerMetreOfDepthSeenFromTheCamera': round(float(np.tan(np.arccos(-SUN @ fw))), 2),
       'source59Faces': oneA(np.ones(59, bool)), 'candidateByZone': {zn: oneB(zone == zn) for zn in ('apron', 'wallA', 'bench', 'wallB', 'rear', 'ramp', 'collar')},
       'note': 'cosToSun 1 = lit head-on, 0 = grazing; the source faces themselves average the value given under source59Faces, so a zone only reads darker by the difference to it'}
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(json.dumps(REP, ensure_ascii=False))
