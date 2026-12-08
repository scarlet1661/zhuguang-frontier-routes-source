"""Independent exact-triangle ownership/convex coverage review of near appendix."""
import importlib.util,collections,json
from pathlib import Path
import numpy as np
LAB=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('q',LAB/'Tools/Review-Qinghe177.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
ROOT=q.ROOT/'evidence-near';out=q.OUT/'qinghe-supplement-review.json';assert not out.exists()
receipt=q.h.verify_package(ROOT);manifest=q.h.read(ROOT/'manifest.json')
for dep in manifest['dependsOn']:
    root=q.ROOT/dep['path'];assert q.h.sha(root/'SHA256SUMS.txt')==dep['sha256sumsSha256']
    if 'manifestSha256' in dep:assert q.h.sha(root/'manifest.json')==dep['manifestSha256']
mapping=q.h.read(ROOT/'data/element-triangle-proposal-map.json');m=q.h.read(q.PACK/'manifest.json')
proposals=q.h.read(q.PACK/'data/collision_proposals.json');byid={p['id']:p for p in proposals}
planes={};fail=[]
for p in proposals:
    if p['shape']=='convex':
        pts=np.array(p['pointsSiteM']);faces=np.array(p['hullFaces']);tri=pts[faces];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1)
        assert (length>1e-10).all();n/=length[:,None];d=np.sum(n*tri[:,0],axis=1)
        edges=collections.Counter(tuple(sorted((int(a),int(b)))) for f in faces for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])))
        assert set(edges.values())=={2} and len(set(faces.ravel()))-len(edges)+len(faces)==2
        assert np.max(pts@n.T-d)<1e-7
        planes[p['id']]=(n,d)
    elif p['shape']=='box':
        x=np.array(p['axisX']);z=np.array(p['axisZ']);y=np.cross(z,x);axes=np.array([x,y,z]);assert np.allclose(axes@axes.T,np.eye(3),atol=1e-8)
def outside(p,tri):
    if p['shape']=='box':return float(np.max(np.abs((tri-p['centre'])@np.array([p['axisX'],np.cross(p['axisZ'],p['axisX']),p['axisZ']]).T)-p['half']))
    n,d=planes[p['id']];return float(np.max(tri@n.T-d))
totals=dict(solid=0,decorative=0,ownElementCovered=0);rows=[]
for part in m['parts']:
    if part['collisionRole']=='surface':continue
    for lod in part['lods']:
        name=Path(lod['fbxFile']).stem;data=mapping['lods'][name];v,f=q.obj_geometry(q.PACK/lod['reviewObjFile']);tri=v[f];assert len(tri)==data['triangles']==len(data['triangleProposal'])
        # Bind the index-based evidence to the actual delivered FBX polygons.
        tree=q.parse_fbx(q.PACK/lod['fbxFile']);g=q.children(next(x for x in tree if x['name']=='Objects'),'Geometry')[0];fv=np.array(q.value(g,'Vertices')).reshape(-1,3);fv=fv[:,[1,0,2]]*[-1,1,1]+part['pivotSiteM'];fi=q.value(g,'PolygonVertexIndex');fan=[];face=[];faceids=[];fid=0
        for i in fi:
            face.append(i if i>=0 else -i-1)
            if i<0:
                for j in range(1,len(face)-1):fan.append([face[0],face[j],face[j+1]]);faceids.append(fid)
                fid+=1;face=[]
        assert np.max(np.abs(fv[np.array(fan)]-tri))<=1e-5
        owner=[None]*len(tri)
        for e in data['elements']:
            for lo,hi in e['triangleRanges']:
                assert 0<=lo<hi<=len(owner)
                for i in range(lo,hi):assert owner[i] is None;owner[i]=e
        assert all(x is not None for x in owner)
        deco={d['triangle']:d for d in data['decoration']};solid=0;maxerr=-1e9
        for i,(t,pi,e) in enumerate(zip(tri,data['triangleProposal'],owner)):
            if e['role']=='decoration':
                assert pi==-2 and i in deco and e['id']=='work_tower_windows' and part['id']=='SM_AGP006_Qinghe_GrainElevator'
                d=deco[i];assert d['face']==faceids[i] and d['element']==e['id'] and d['parent']=='work_tower'
                key=';'.join(','.join(f'{x:.4f}' for x in p) for p in t);assert key==d['key']
                assert np.min(t[:,2])>=4.68-1e-6
                parent=[p for p in proposals if part['id'] in p['partIds'] and p.get('elementId')=='work_tower']
                err=min(outside(p,t) for p in parent);assert err<=.150001
                totals['decorative']+=1;continue
            assert e['role']=='solid' and i not in deco and pi>=0
            pid=data['proposalIds'][pi];assert pid in e['proposals'];p=byid[pid];assert p['elementId']==e['id'] and part['id'] in p['partIds']
            err=outside(p,t);maxerr=max(maxerr,err);solid+=1;totals['solid']+=1
            if err<=2e-6:totals['ownElementCovered']+=1
            else:fail.append(dict(lod=name,triangle=i,proposal=pid,outsideM=err))
        rows.append(dict(lod=name,solidTriangles=solid,decorationTriangles=len(deco),maxOutsideOwnProxyM=maxerr))
assert totals['solid']==2912 and totals['decorative']==144
params=q.h.read(ROOT/'data/preview-render-params.json')
result=dict(task='MAIN177',package=receipt,passed=not fail,failures=fail,totals=totals,rows=rows,
    independentlyCheckedConvexes=len(planes),boxes=sum(p['shape']=='box' for p in proposals),terrainSurfaces=4,
    exactDeliveredFbxTriangleIndexBinding=True,decorationAabbExemptionUsed=False,
    previewParameterAppendixReceived=True,previewParameterMethod=params['method'],
    nativeCollisionVerified=False,gpuVerified=False,installed=False,
    notes=['72 decorative window triangles per LOD (144 total), not 60. 60 per LOD extend beyond the parent; all decorative ownership is explicit.',
           '2912 solid triangles have all three corners in a single convex/box belonging to their own element. Convexity therefore covers each entire triangle.',
           'Source hull closedness and point/face halfspaces checked; native Chaos float cooking still pending.',
           'Near terrain normals still require continuity correction; exact positions alone do not close shading acceptance.'])
q.h.write(out,result);print(json.dumps(dict(passed=not fail,files=receipt['count'],totals=totals,convexes=len(planes),failures=fail)))
