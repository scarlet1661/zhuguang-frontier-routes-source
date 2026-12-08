"""Read-only CPU localization of E409-01 against the already captured camera.
No Blender, image rendering, Unreal, package writes, or personal save access.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/Exterior410'
PACKAGE = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0'
H = '08b721c73fd9a8e9c4de12f77aabf8d973ae2e0a1b1363b4bcb4efbd7a50ae40'
SOURCE = LAB/'SourceData/FBX/batch_013.fbx'
SOURCE_H = 'e1112292e8e744e909c445b375d2def103bfe4b663108f5914b953da05034427'

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-30)

def geometry(models, manifest, reader):
    points, normals, ids, faces = [], [], [], []
    for pid, m in models.items():
        assert np.all(m['sizes'] == 3), 'This localization requires triangle FBX'
        ix = reader.triangles(m)
        points.append(m['V'][m['corners'][ix]]*[100, -100, 100] + manifest[pid]['originUeCm'])
        normals.append(unit(m['N'][ix]*[1, -1, 1]))
        ids.extend([pid]*len(ix)); faces.extend(range(len(ix)))
    return np.concatenate(points), np.concatenate(normals), ids, np.asarray(faces)

def hits(eye, directions, triangles, normals):
    a = triangles[:, 0]; e1 = triangles[:, 1]-a; e2 = triangles[:, 2]-a
    tvec = eye-a; qvec = np.cross(tvec, e1)
    rows = []
    for first in range(0, len(directions), 24):
        d = directions[first:first+24]
        p = np.cross(d[:, None, :], e2)
        det = np.einsum('ij,kij->ki', e1, p)
        inv = np.divide(1., det, out=np.zeros_like(det), where=np.abs(det)>1e-12)
        u = np.einsum('ij,kij->ki', tvec, p)*inv
        v = np.einsum('kj,ij->ki', d, qvec)*inv
        t = np.einsum('ij,ij->i', e2, qvec)[None, :]*inv
        valid = (np.abs(det)>1e-12)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>0)
        depths = np.where(valid, t, np.inf); j = depths.argmin(axis=1); r = np.arange(len(d))
        depth = depths[r, j]; uu, vv = u[r, j], v[r, j]
        nn = unit(normals[j, 0]*(1-uu-vv)[:, None]+normals[j, 1]*uu[:, None]+normals[j, 2]*vv[:, None])
        for k in range(len(d)):
            rows.append((int(j[k]), float(depth[k]), nn[k]))
    return rows

def check_intersector():
    t = np.array([[[0,0,5],[1,0,5],[0,1,5]]], dtype=float)
    n = np.array([[[0,0,-1]]*3], dtype=float)
    a = hits(np.array([0.,0.,0.]), unit(np.array([[.2,.2,5],[2,2,5],[0,0,-1]], dtype=float)), t, n)
    assert np.isfinite(a[0][1]) and abs(a[0][1]-np.linalg.norm([.2,.2,5]))<1e-10
    assert not np.isfinite(a[1][1]) and not np.isfinite(a[2][1])

def run():
    check_intersector()
    assert sha(PACKAGE/'SHA256SUMS.txt') == H and sha(SOURCE) == SOURCE_H
    entries = {line[64:].strip().removeprefix('*'):line[:64] for line in (PACKAGE/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines() if line}
    dependencies = ['source/k1_fbx.py','fbx/part_02484.fbx','fbx/part_02487.fbx','fbx/part_02478.fbx']
    assert all(sha(PACKAGE/p)==entries[p] for p in dependencies)
    spec = importlib.util.spec_from_file_location('e409_fbx_readonly', PACKAGE/'source/k1_fbx.py')
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    manifest = {p['id']:p for p in json.loads((LAB/'Automation/Evidence/Exterior406/source-index.json').read_bytes())['parts']}
    wanted = {'part_02484','part_02487','part_02478'}
    before = reader.batch_models(SOURCE, wanted=wanted)
    after = {}
    for pid in sorted(wanted):
        after.update(reader.batch_models(PACKAGE/('fbx/'+pid+'.fbx'), wanted={pid}))
    assert set(before)==wanted and set(after)==wanted
    bg, bn, bi, bf = geometry(before, manifest, reader)
    ag, an, ai, af = geometry(after, manifest, reader)
    eye = np.array([1100.,-2200.,850.])
    pitch, yaw = np.radians([-15.981155,117.910271])
    forward = np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right = np.array([-np.sin(yaw),np.cos(yaw),0.]); up = np.cross(forward,right)
    focal = 960/np.tan(np.radians(38))
    xy = np.array([(x+.5,y+.5) for y in range(497,533) for x in range(1094,1184)])
    rays = unit(forward+(xy[:,0,None]-960)/focal*right-(xy[:,1,None]-540)/focal*up)
    b, a = hits(eye, rays, bg, bn), hits(eye, rays, ag, an)
    pairs=[]
    for i, ((bj,bt,bn_), (aj,at,an_)) in enumerate(zip(b,a)):
        if not (np.isfinite(bt) and np.isfinite(at)):continue
        if bi[bj]!='part_02487' or ai[aj]!='part_02487':continue
        pairs.append(dict(pixel=xy[i].tolist(), sourceFace=int(bf[bj]), candidateFace=int(af[aj]),
            sourcePointUeCm=(eye+rays[i]*bt).tolist(),candidatePointUeCm=(eye+rays[i]*at).tolist(),
            distanceDeltaCm=abs(at-bt), normalAngleDeg=float(np.degrees(np.arccos(np.clip(bn_@an_,-1,1)))),
            sourceNormal=bn_.tolist(),candidateNormal=an_.tolist()))
    assert pairs, 'No shoulder pair in the native image locator'
    same = [r for r in pairs if r['distanceDeltaCm']<=.001]
    assert same, 'No surface-position-matched rays: do not infer normal-only change'
    ordered = sorted(same,key=lambda x:x['normalAngleDeg'],reverse=True)
    corner_pairs = []
    for sf, cf in dict.fromkeys((r['sourceFace'],r['candidateFace']) for r in ordered[:24]):
        bm, am = before['part_02487'], after['part_02487']
        bc = reader.triangles(bm)[sf]; ac = reader.triangles(am)[cf]
        bv = bm['V'][bm['corners'][bc]]; av = am['V'][am['corners'][ac]]
        pairing = np.linalg.norm(av[:,None,:]-bv[None,:,:],axis=-1).argmin(axis=1)
        error = float(np.max(np.linalg.norm(av-bv[pairing],axis=-1))*100)
        matched = len(set(pairing.tolist()))==3 and error<=.001
        row = dict(sourceFace=sf,candidateFace=cf,sameTriangleVertices=matched,maxVertexDeltaCm=error)
        if matched:
            bn_ = unit(bm['N'][bc[pairing]]); an_ = unit(am['N'][ac])
            flat = unit(np.cross(av[1]-av[0], av[2]-av[0]))
            row.update(sourceNormalsFile=bn_.tolist(),candidateNormalsFile=an_.tolist(),
                cornerNormalAngleDeg=np.degrees(np.arccos(np.clip(np.sum(bn_*an_,axis=-1),-1,1))).tolist(),
                sourceDotGeometricNormal=(bn_@flat).tolist(),candidateDotGeometricNormal=(an_@flat).tolist())
        corner_pairs.append(row)
    report = dict(task='MAIN410',purpose='E409-01 readonly surface/normal localization, not a rendering pass',
        packageSha256sums=H,sourceSha256=SOURCE_H,intersectorSanityPassed=True,
        camera=dict(eyeUeCm=eye.tolist(),pitch=-15.981155,yaw=117.910271,fovH=76,width=1920,height=1080),
        locator=[1094,497,1184,533],rays=len(xy),bothShoulderRays=len(pairs),sameSurfaceWithin001Cm=len(same),
        maxSurfaceDeltaCm=max(p['distanceDeltaCm'] for p in pairs),
        normalAngleAtSameSurface=dict(max=max(p['normalAngleDeg'] for p in same),median=float(np.median([p['normalAngleDeg'] for p in same]))),
        sourceFaces=sorted(set(p['sourceFace'] for p in same)),candidateFaces=sorted(set(p['candidateFace'] for p in same)),
        strongestNormalChanges=ordered[:24],exactTriangleCornerPairs=corner_pairs,
        inputFiles={p:entries[p] for p in dependencies},
        limitations=['CPU rays against the three approved parts only; other ship parts are not visibility-tested here.',
                      'Interpolated FBX normals only: this is not measured GPU lighting, aliasing or temporal flicker.',
                      'Pixel locator comes from MAIN409 existing native frames; no new screenshots.'],
        authorFilesChanged=False,productionChanged=False,gpuUsed=False)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'corner-localization.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['rays','bothShoulderRays','sameSurfaceWithin001Cm','maxSurfaceDeltaCm','normalAngleAtSameSurface','sourceFaces','candidateFaces']}))

if __name__ == '__main__':
    run()
