"""Read-only P23 identity and exact plane/triangle intersection, independent of author sampling."""
import sys
import numpy as np
from common import *
sys.path.insert(0,str(P/'source'))
import k6_fbxio as K

def mesh(p):
    doc=K.read(str(p));obj=next(x for x in doc['top'] if x.name=='Objects');g=obj.one('Geometry')
    vs=K.value(g.one('Vertices').props[0]).reshape(-1,3)*[1,-1,1]
    indices=K.value(g.one('PolygonVertexIndex').props[0]);faces=[];start=0
    for i,v in enumerate(indices):
        if v<0:
            face=indices[start:i+1].copy();face[-1]=-face[-1]-1;faces.append(face);start=i+1
    tris=np.array([vs[[f[0],f[k],f[k+1]]] for f in faces for k in range(1,len(f)-1)])
    return obj,g,vs,tris

def inside(p,poly):
    y,z=p;result=False
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        if (a[1]>z)!=(b[1]>z) and y<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]:result=not result
    return result

def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def segments(a,b,c,d):
    u=b-a;v=d-c;den=cross(u,v)
    if abs(den)<1e-9:return False
    t=cross(c-a,v)/den;s=cross(c-a,u)/den
    return -1e-8<=t<=1+1e-8 and -1e-8<=s<=1+1e-8

def main():
    assert sha(P/'SHA256SUMS.txt')=='af60f0bc411ec18399ae407cc6d33f84ce3ad8d9f9ea3e876922fcf8af952bb0'
    listed={}
    for row in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,n=row.split(maxsplit=1);n=n.lstrip('*');q=(P/n).resolve();assert q.is_relative_to(P.resolve())
        assert sha(q)==h,n;listed[n]=h
    assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(listed)|{'SHA256SUMS.txt'}
    for ref in read(P/'data/sources.json').values():assert sha(L.parent/ref['path'])==ref['sha256']
    obj,g,vs,ts=mesh(P/'fbx/SM_C03_CockpitClosure.fbx')
    assert len(vs)==94 and len(ts)==92 and np.isfinite(ts).all()
    assert np.allclose(vs[:,0],933.5) and vs[:,2].min()==100 and vs[:,2].max()==205 and np.abs(vs[:,1]).max()<=285
    # Reflection into UE's left-handed coordinates reverses a right-handed cross
    # product. Check exported FBX winding and normals before that reflection.
    raw=ts*[1,-1,1]
    norms=np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0]);assert (norms[:,0]<0).all()
    normals=K.value(g.one('LayerElementNormal').one('Normals').props[0]).reshape(-1,3)
    assert np.allclose(normals,[-1,0,0])
    assert len(g.find('LayerElementUV'))==2
    mats=obj.find('Material');assert len(mats)==1 and b'mat_0028' in K.value(mats[0].props[1])
    rp=read(P/'data/p23-report.json');outline=np.array(rp['outlineUECm'])
    assert all(inside(t.mean(axis=0)[1:],outline) for t in ts)
    intersections={}
    sources=read(P/'data/sources.json')
    for tag in ('p22Interior','p18r1Hull','glass','p8Deck'):
        _,_,_,source=mesh(L.parent/sources[tag]['path']);hits=[]
        for i,t in enumerate(source):
            dx=t[:,0]-933.5
            if dx.min()>1e-8 or dx.max()<-1e-8:continue
            pts=[]
            for a,b in zip(t,np.roll(t,-1,axis=0)):
                da=a[0]-933.5;db=b[0]-933.5
                if abs(da)<1e-8:pts.append(a[1:])
                if da*db<0:pts.append((a+(b-a)*da/(da-db))[1:])
            if any(inside(p,outline) for p in pts):hits.append(i);continue
            if len(pts)>=2 and any(segments(pts[0],pts[1],a,b) for a,b in zip(outline,np.roll(outline,-1,axis=0))):hits.append(i)
        intersections[tag]=hits
    assert not any(intersections.values()),intersections
    # Native import must independently verify actual converted bounds and winding.
    write(E/'cpu-review.json',dict(passed=True,packageSHA256SUMS=sha(P/'SHA256SUMS.txt'),files=len(listed)+1,
        sourceSHA256=sources,triangles=len(ts),vertices=len(vs),bounds=[vs.min(axis=0).tolist(),vs.max(axis=0).tolist()],
        allAftFacing=True,uvChannels=2,slot='mat_0028',exactTrianglePlaneIntersections=intersections,
        heightDeviationCm=10,heightDecision='Allow 205 cm for isolated native/visual review, conditional on clear glazing and screens; final acceptance pending.',
        authorClearanceLimitation='Author clearance3d sampled polygons despite exact wording. Independently tested actual triangle/plane segments against closure outline.',
        residualGap=read(SHIP/'handoff-main517.json')['residualGap'],authorRayReport=read(P/'data/ray-protection.json'),
        fullHeadMovementVerified=False,unrealVerified=False,gpuVerified=False,installed=False))
    print('P23 identities, 92 triangles, aft winding, two UV layers and exact plane intersections passed.')
if __name__=='__main__':main()
