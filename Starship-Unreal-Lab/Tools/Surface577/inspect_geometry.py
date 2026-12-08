"""Independent raw-geometry inspection pinned to content, reusable after freezing."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
from diagnose import L, E, PACKAGE, read, ref, sha, write, module
sys.path[:0] = [str(L/'Tools/Rock568'), str(L/'Tools/Environment571')]
import mesh_delta as fbx
from check_overlap import inside
sat = module('surface577_sat', L/'Tools/Foundation574/admit.py').box_contacts


def key(tri):
    return tuple(sorted(tuple(p) for p in np.round(tri, 8)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fbx', type=Path, required=True)
    parser.add_argument('--author-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(E.resolve()) and not out.exists()
    old = PACKAGE/'fbx/SM_W14_MotherRock.fbx'
    assert sha(old) == '4ddf9133f6f76f7835e820ba371a47283d08b53734d5a83412895f7a47ab736b'
    report_bytes=args.author_report.read_bytes()
    report_digest=hashlib.sha256(report_bytes).hexdigest()
    report=json.loads(report_bytes)
    identity = ref(args.fbx)
    assert identity['sha256'] == report['mesh']['sha256']
    a_doc, b_doc = fbx.k.read(old), fbx.k.read(args.fbx)
    a, b = fbx.arrays(a_doc), fbx.arrays(b_doc)
    for kind in ('GlobalSettings',):
        left = next(n for n in a_doc['top'] if n.name == kind)
        right = next(n for n in b_doc['top'] if n.name == kind)
        assert fbx.fingerprint(left) == fbx.fingerprint(right)
    assert [fbx.fingerprint(n) for n in a['objects'].find('Model')] == [fbx.fingerprint(n) for n in b['objects'].find('Model')]
    assert b['names'] == ['MI_W14_RockFace', 'MI_W11_CutFace']
    assert len(b['triangles']) <= 16000 and len(b['triangles']) == report['mesh']['triangles']
    domain = set()
    for interval in report['domain']['sourceTriangleIds']:
        domain.update(range(interval[0], interval[-1]+1))
    site_a, site_b = a['triangles'][:,:,[1,0,2]], b['triangles'][:,:,[1,0,2]]
    assert len(domain) == report['domain']['sourceTriangles']
    assert all(a['slots'][i] == 0 and site_a[i,:,0].min() >= -1e-7 for i in domain)
    by_pos = defaultdict(list)
    for j, t in enumerate(b['triangles']): by_pos[key(t)].append(j)
    retained, cut, max_pos, max_cut_uv, max_normal = set(), 0, 0., 0., 0.
    for i, tri in enumerate(a['triangles']):
        if i in domain: continue
        found = None
        for j in by_pos[key(tri)]:
            if j in retained or a['slots'][i] != b['slots'][j]: continue
            # Cyclic permutations preserve winding. Reversed triangles fail.
            for rotation in range(3):
                order = np.roll(np.arange(3), rotation)
                err = float(np.abs(tri-b['triangles'][j,order]).max())
                if err <= 1e-7: found = j, order, err; break
            if found: break
        assert found, ('Changed protected source triangle',i)
        j, order, err = found
        retained.add(j); max_pos=max(max_pos,err)
        normal_error=float(np.abs(a['normals'][i]-b['normals'][j,order]).max())
        max_normal=max(max_normal,normal_error)
        assert normal_error < 1e-7, ('Changed protected normal',i,normal_error)
        if a['slots'][i] == 1:
            cut+=1;uv_error=float(np.abs(a['uv'][i]-b['uv'][j,order]).max())
            max_cut_uv=max(max_cut_uv,uv_error)
            assert uv_error < 1e-8,('Changed cut-face UV',i,uv_error)
    assert cut == 4457 and np.bincount(b['slots'])[1] == cut
    changed = sorted(set(range(len(site_b)))-retained)
    assert site_b[changed,:,0].min() >= -1e-7
    edges = np.concatenate([b['indices'][:,[0,1]],b['indices'][:,[1,2]],b['indices'][:,[2,0]]])
    keys, counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert np.all(counts==2),'Open/nonmanifold edge'
    assert len(np.unique(edges,axis=0))==len(edges),'Inconsistent directed edge winding'
    cross=np.cross(b['triangles'][:,1]-b['triangles'][:,0],b['triangles'][:,2]-b['triangles'][:,0])
    area=np.linalg.norm(cross,axis=1)*.5
    assert area.min()>.0001
    dots=np.einsum('ij,ij->i',cross,b['normals'].mean(1))/np.linalg.norm(cross,axis=1)
    assert dots.min()>0,('Opposed geometric/imported normals',float(dots.min()))
    bounds=np.array([site_b.min((0,1)),site_b.max((0,1))])
    old_bounds=np.array([site_a.min((0,1)),site_a.max((0,1))])
    assert np.all(bounds[0]>=old_bounds[0]-1e-7) and np.all(bounds[1]<=old_bounds[1]+1e-7)
    protected=read(L/'Automation/Evidence/Environment571/protection.json')['originalKeepClearCm']
    protected['runtimePad']={'min':[-7000,-6000,-215],'max':[7000,6000,-165]}
    protection=[]
    for name,box in protected.items():
        lo,hi=np.array(box['min']),np.array(box['max'])
        hits=sat(site_b,lo,hi);contained=inside((lo+hi)/2,site_b)
        assert not len(hits) and not contained,name
        protection.append(dict(name=name,triangleContacts=len(hits),boxCentreInside=contained))
    assert sha(args.fbx)==identity['sha256'],'Author changed FBX while inspecting; do not publish stale evidence'
    assert sha(args.author_report)==report_digest,'Author changed report during inspection'
    out.mkdir(parents=True)
    (out/'source-author-report.json').write_bytes(report_bytes)
    uv=b['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
    np.savez_compressed(out/'native-expected.npz',triangles=b['triangles']*[1,-1,1],
                        normals=b['normals']*[1,-1,1],uv=uv,slots=b['slots'])
    write(out/'geometry.json',dict(passed=True,source=ref(old),candidate=identity,authorReport=ref(out/'source-author-report.json'),
        authorReportOrigin=str(args.author_report),
        triangles=len(site_b),vertices=len(b['vertices']),slots=b['names'],slotTriangles=np.bincount(b['slots']).tolist(),
        sourceChangeDomain=len(domain),retainedSourceTriangles=len(retained),newTriangles=len(changed),cutFacesUnchanged=cut,
        maximumProtectedCornerErrorCm=max_pos,maximumProtectedNormalError=max_normal,maximumCutUVError=max_cut_uv,
        closedOrientedManifold=True,minimumAreaCm2=float(area.min()),minimumFaceNormalDot=float(dots.min()),
        boundsSiteCm=bounds.tolist(),nativeMin=(b['triangles']*[1,-1,1]).min((0,1)).tolist(),
        nativeMax=(b['triangles']*[1,-1,1]).max((0,1)).tolist(),protection=protection,
        scope='Independent raw positions/winding/normals/UV/slot/axis checks, closed manifold and exact triangle-AABB/centre-containment checks. Not full self-intersection or continuous source-volume inclusion proof.',
        frozenPackageIdentityChecked=False,nativeImported=False,gpuVerified=False,installed=False,
        reusableWhen='Candidate FBX SHA and relevant dependency SHAs match this record. Do not rerun just because a package was frozen.'))
    print(dict(passed=True,sha=identity['sha256'],triangles=len(site_b),retained=len(retained),cut=cut))


if __name__=='__main__':main()
