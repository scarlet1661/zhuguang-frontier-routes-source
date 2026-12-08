"""Read-only P18r1 delta review. Full triangle distances catch risks missed by corner samples."""
import sys
from pathlib import Path
from collections import Counter
import numpy as np
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
P = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path[:0] = [str(L/'Tools/Detail509'), str(L/'Tools')]
import check_candidate as reader
from Session370.capture import read, write, sha


def segment_distance(a, b, c, d):
    """One segment against N segments, including parallel and endpoint cases."""
    u, v, w = b-a, d-c, a-c
    aa, bb, cc = u@u, v@u, np.einsum('ij,ij->i', v, v)
    dd, ee = w@u, np.einsum('ij,ij->i', v, w)
    den = aa*cc-bb*bb
    s = np.divide(bb*ee-cc*dd, den, out=np.zeros_like(den), where=abs(den)>1e-12)
    s = np.clip(s, 0, 1)
    t = np.divide(bb*s+ee, cc, out=np.zeros_like(cc), where=cc>1e-12)
    s = np.where(t<0, np.clip(-dd/max(aa,1e-12),0,1), s)
    s = np.where(t>1, np.clip((bb-dd)/max(aa,1e-12),0,1), s)
    t = np.clip(t, 0, 1)
    return np.linalg.norm(w+s[:,None]*u-t[:,None]*v, axis=1)


def point_triangle(p, triangles):
    a, ab, ac = triangles[:,0], triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0]
    n = np.cross(ab,ac); nn = np.einsum('ij,ij->i',n,n)
    distance = np.einsum('ij,ij->i',p-a,n)/np.sqrt(np.maximum(nn,1e-30))
    q = p-distance[:,None]*n/np.sqrt(np.maximum(nn,1e-30))[:,None]
    d00=np.einsum('ij,ij->i',ab,ab); d01=np.einsum('ij,ij->i',ab,ac); d11=np.einsum('ij,ij->i',ac,ac)
    d20=np.einsum('ij,ij->i',q-a,ab); d21=np.einsum('ij,ij->i',q-a,ac)
    den=d00*d11-d01*d01
    v=np.divide(d11*d20-d01*d21,den,out=np.full_like(den,np.inf),where=abs(den)>1e-20)
    w=np.divide(d00*d21-d01*d20,den,out=np.full_like(den,np.inf),where=abs(den)>1e-20)
    result=np.where((v>=-1e-10)&(w>=-1e-10)&(v+w<=1+1e-10),abs(distance),np.inf)
    for k in range(3):
        c,d=triangles[:,k],triangles[:,(k+1)%3]; e=d-c
        t=np.clip(np.einsum('ij,ij->i',p-c,e)/np.maximum(np.einsum('ij,ij->i',e,e),1e-30),0,1)
        result=np.minimum(result,np.linalg.norm(p-c-t[:,None]*e,axis=1))
    return result


def segment_triangle(a,b,triangles):
    result=np.minimum(point_triangle(a,triangles),point_triangle(b,triangles))
    e1=triangles[:,1]-triangles[:,0]; e2=triangles[:,2]-triangles[:,0]
    h=np.cross(b-a,e2); det=np.einsum('ij,ij->i',e1,h)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-12)
    s=a-triangles[:,0]; u=inv*np.einsum('ij,ij->i',s,h); q=np.cross(s,e1)
    v=inv*(q@(b-a)); t=inv*np.einsum('ij,ij->i',e2,q)
    hit=(abs(det)>1e-12)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>=-1e-9)&(t<=1+1e-9)
    result[hit]=0
    for k in range(3): result=np.minimum(result,segment_distance(a,b,triangles[:,k],triangles[:,(k+1)%3]))
    return result


def triangle_distance(t, others):
    result=np.full(len(others),np.inf)
    for k in range(3):
        result=np.minimum(result,segment_triangle(t[k],t[(k+1)%3],others))
        # Reverse edges catch an enclosed parallel face and an edge piercing its interior.
        result=np.minimum(result,np.array([segment_triangle(o[k],o[(k+1)%3],t[None])[0] for o in others]))
    return result


def triangles(faces):
    return np.array([[f['position'][0],f['position'][i],f['position'][i+1]] for f in faces for i in range(1,len(f['position'])-1)])


def main():
    package=P/'candidate-p18-hull-nozzles-r1'; candidate=package/'fbx/SM_C03_Hull.fbx'
    assert sha(package/'SHA256SUMS.txt')=='cf19dcecfbff6b1cc426e21d14f72ec456ab3e5fe3c5660520aa29543c6b608a'
    assert sha(candidate)=='9084b99523369594e6f1ed1726143849741d4bbeb64ff31cd82e0e4c04ef2354'
    baseline=read(L/'Automation/Evidence/Detail512/p18-baseline-review.json'); assert baseline['passed']
    source=P/'candidate-p18-hull-nozzles/fbx/SM_C03_Hull.fbx'; assert sha(source)==baseline['candidateSHA256']
    old,new=reader.load_mesh(source),reader.load_mesh(candidate)
    mapping=read(package/'data/part-map.json'); assert set(mapping['pieces'])=={'hull_shell_coat'}
    row=mapping['pieces']['hull_shell_coat']; assert row['old']==dict(faceStart=0,faceCount=819)
    assert row['new']==dict(faceStart=0,faceCount=893) and row['wallFaces']==74
    changed=set(row['insetFaces']); assert len(changed)==34 and min(changed)>=0 and max(changed)<819
    a,b=old['faces'],new['faces']; protected=0; max_depth=0
    for i,f in enumerate(a):
        g=b[i if i<819 else i+74]
        if i not in changed:
            assert reader.signature(f)==reader.signature(g),('protected face',i)
            protected+=1
        else:
            assert f['slot']==g['slot'] and np.array_equal(f['uv'][0],g['uv'][0])
            delta=g['position']-f['position']; depth=np.linalg.norm(delta,axis=1)
            max_depth=max(max_depth,float(depth.max())); assert depth.max()<=8+1e-6
            normals=f['normal']*[1,-1,1]
            assert np.all(np.einsum('ij,ij->i',delta,normals)<-1e-6)
    assert all(old[k]==new[k] for k in ('slots','uvNames','transforms','globalSettings'))
    vertices=lambda fs:{tuple(p) for f in fs for p in f['position']}
    assert vertices(a)<=vertices(b)  # Face-referenced vertices, not unreferenced FBX control points.
    walls=b[819:893]; assert all(f['slot']=='mat_0003' for f in walls)
    edge=lambda p,q:tuple(sorted((tuple(np.round(p,6)),tuple(np.round(q,6)))))
    edges=lambda fs:Counter(edge(p,f['position'][(j+1)%len(f['position'])]) for f in fs for j,p in enumerate(f['position']))
    before,after=edges(a),edges(b)
    assert {e:c for e,c in before.items() if c!=2}=={e:c for e,c in after.items() if c!=2},'new open/nonmanifold edge'
    revised=[b[i] for i in sorted(changed)]+walls; tris=triangles(revised)
    boundary=[e for e,c in before.items() if c==1]
    aperture=float(min(segment_triangle(np.array(e[0]),np.array(e[1]),tris).min() for e in boundary))
    cabin=triangles(reader.load_mesh(P/'candidate-p17-cockpit-detail/fbx/SM_C03_Interior.fbx')['faces'])
    cmin,cmax=cabin.min(1),cabin.max(1); clearance=8.; pairs=0
    for t in tris:
        mask=np.all(cmax>=t.min(0)-clearance,axis=1)&np.all(cmin<=t.max(0)+clearance,axis=1)
        nearby=cabin[mask]; pairs+=len(nearby)
        if len(nearby): clearance=min(clearance,float(triangle_distance(t,nearby).min()))
    all_points=np.vstack([f['position'] for f in b]); count=sum(len(f['position'])-2 for f in b)
    result=dict(passed=aperture>=8-1e-6 and clearance>1.,candidatePath=str(candidate),candidateSHA256=sha(candidate),
        packageSHA256SUMS=sha(package/'SHA256SUMS.txt'),sourceSHA256=sha(source),protectedFaces=protected,
        changedFloors=34,newWalls=74,trianglesBefore=5456,trianglesAfter=count,netBatch=count-4250,totalGoalNet=3044+count-4250,
        boundsUECm=[all_points.min(0).tolist(),all_points.max(0).tolist()],maximumInsetCm=max_depth,
        minimumDistanceToOpenEdgesCm=aperture,minimumCabinTriangleDistanceCm=clearance,nearbyTrianglePairs=pairs,
        originalReferencedVerticesPreserved=True,edgeIncidencePreserved=True,
        scope='Full changed-triangle/open-edge distance and changed-triangle/cabin-triangle distance, with exact retained face attributes. No native or visual acceptance.',
        unrealVerified=False,gpuVerified=False,installed=False)
    assert count==5604 and count-4250<=8000 and result['totalGoalNet']<=30000
    write(L/'Automation/Evidence/Detail512/cpu-review.json',result)
    print(result)
    assert result['passed'],'Review actual aperture/interior clearance before importing'


if __name__=='__main__':main()
