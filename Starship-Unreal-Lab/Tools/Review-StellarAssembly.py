"""MAIN174: independent A-r3/B-r2 cross-slice intersections and dependency lock.

Uses all triangle separating axes (including coplanar axes), not author's
reports. Cross-slice surface intersections only; no GPU/physics claim.
"""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json,hashlib,itertools
import numpy as np
import stellar_geometry as geo
LAB=Path(__file__).resolve().parents[1];ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
A=ART/'ART-GP-006-main172-fix/staging/ART-GP-006A-haven-r3'
B=ART/'ART-GP-006-hullfix-main171/staging/ART-GP-006B-haven-ring-r2'
OUT=LAB/'Automation/Evidence/NativeCollision-20261026/assembly-review.json'
assert not OUT.exists()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def intersect(a,b):
    ea=np.roll(a,-1,axis=0)-a;eb=np.roll(b,-1,axis=1)-b
    na=np.cross(ea[0],ea[1]);nb=np.cross(eb[:,0],eb[:,1]);ok=np.ones(len(b),bool)
    axes=[np.broadcast_to(na,(len(b),3)),nb]
    axes += [np.cross(x,eb[:,j]) for x in ea for j in range(3)]
    # Coplanar triangles require axes within their common plane as well.
    axes += [np.broadcast_to(np.cross(na,x),(len(b),3)) for x in ea]
    axes += [np.cross(nb,eb[:,j]) for j in range(3)]
    for ax in axes:
        length=np.linalg.norm(ax,axis=1);valid=length>1e-12;ax=ax/np.maximum(length,1e-30)[:,None]
        x=ax@a.T;y=np.einsum('nvc,nc->nv',b,ax)
        ok &= ~valid | ((x.max(1)>=y.min(1)-1e-8)&(y.max(1)>=x.min(1)-1e-8))
    return ok
base=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
tests=np.array([[[.5,.5,-1],[.5,.5,1],[1,.5,0]],[[1.5,1.5,0],[3,1.5,0],[1.5,3,0]],base+[0,0,1],base+[.1,.1,0]])
assert list(intersect(base,tests))==[True,False,False,True]
ma,mb=read(A/'manifest.json'),read(B/'manifest.json');models={}
for tag,root,m in [('A',A,ma),('B',B,mb)]:
    for p in m['parts']:
        _,t=geo.load_obj(root/p['reviewObjFile']);models[(tag,p['id'])]=t
        assert sha(root/p['reviewObjFile'])==p['reviewObjSha256']
rows=[];separated=[]
allowed={('SM_AGP006_Haven_BerthGroupC','SM_AGP006_Haven_SpineInner'),('SM_AGP006_Haven_DeckFrame','SM_AGP006_Haven_SpineInner')}
for pa in ma['parts']:
    for pb in mb['parts']:
        ta=models[('A',pa['id'])];tb=models[('B',pb['id'])]
        lo=np.maximum(ta.min((0,1)),tb.min((0,1)));hi=np.minimum(ta.max((0,1)),tb.max((0,1)))
        gap=float(np.linalg.norm(np.maximum(lo-hi,0)))
        if gap>0:separated.append(dict(a=pa['id'],b=pb['id'],aabbLowerBoundGapM=gap));continue
        hits=[];candidate=0;blo,bhi=tb.min(1),tb.max(1)
        for i,t in enumerate(ta):
            ids=np.flatnonzero(np.all(bhi>=t.min(0)-1e-8,1)&np.all(blo<=t.max(0)+1e-8,1));candidate+=len(ids)
            if len(ids):hits += [(i,int(j)) for j in ids[intersect(t,tb[ids])]]
        if hits:assert (pa['id'],pb['id']) in allowed,(pa['id'],pb['id'],hits[:3])
        rows.append(dict(a=pa['id'],b=pb['id'],broadPairs=candidate,intersectingPairs=hits,uniqueATriangles=len({x[0] for x in hits}),
                         intentionalRootJoint=(pa['id'],pb['id']) in allowed))
# Independent OBB SAT for the claimed cross-package join overlap list.
ca=read(A/'data/collision_proposals.json');cb=read(B/'data/collision_proposals.json')
def obb_overlap(a,b):
    aa,ha=geo.obb_basis(a);bb,hb=geo.obb_basis(b);delta=np.asarray(a['centre'])-b['centre']
    for ax in list(aa)+list(bb)+[np.cross(x,y) for x in aa for y in bb]:
        norm=np.linalg.norm(ax)
        if norm<1e-12:continue
        ax=ax/norm
        if abs(delta@ax)>abs(aa@ax)@ha+abs(bb@ax)@hb+1e-8:return False
    return True
overlap=[]
for a in ca:
    if a['shape']!='box':continue
    for b in cb:
        if b['shape']=='box' and obb_overlap(a,b):overlap.append([a['id'],b['id']])
declared=read(ART/'ART-GP-006-main172-fix/staging/evidence/combined-006A-006B.json')
assert sorted(overlap)==sorted(declared['proposalOverlaps'])
for row in rows:
    d=next(x for x in declared['intersections'] if row['a'].endswith(x['006A']) and row['b'].endswith(x['006B']))
    assert row['uniqueATriangles']==d['intersectingTriangles006A']
result=dict(task='MAIN174',passed=True,partsA=len(ma['parts']),partsB=len(mb['parts']),
            sourceManifests={str(A/'manifest.json'):sha(A/'manifest.json'),str(B/'manifest.json'):sha(B/'manifest.json')},
            intersectionMethod='Triangle SAT, normals and edge cross products, plus coplanar in-plane axes; tolerance 1e-8 m; touching included',
            intersections=rows,aabbSeparatedPairs=separated,obbRootOverlaps=overlap,
            controls=['noncoplanar crossing','coplanar separated despite overlapping bounds','parallel separated','coplanar area overlap'],
            installationDependency=dict(required=['006A-r3','006B-r2'],oldBCompanionRole='read-only visual baseline; not install source',
                                        status='engineering candidate binding; blocked on native physics integration and GPU'),
            limits=['Author exact nearest-surface distances not independently recalculated; reported AABB gaps are lower bounds.',
                    'Root joints are intentional geometric overlaps; seam appearance still requires art/GPU inspection.',
                    'Whole-object containment, rotating vessel, moving mechanisms and rendered LOD transitions are not certified by triangle intersections.'])
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=True,crossPairs=len(rows)+len(separated),rootIntersections=[r['uniqueATriangles'] for r in rows],obbOverlaps=len(overlap))))
