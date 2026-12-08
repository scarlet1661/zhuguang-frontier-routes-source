"""Form a single beaded sheet below the four existing boarding-side louvres."""
from pathlib import Path
from collections import defaultdict
import hashlib
import json
import sys

import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderPump981 import model as pump
from K01Shoulder836.model.build import Form
from K01Service838.model import vanes

io=pump.io
key=pump.key
row=pump.read(pump.out/'manifest.json')['parts'][key]
source=pump.out/row['fbx']
assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256']
out=pump.ev/here.name/'model'
raw=io.source.batch_models(source,{key})[key]
surface=io.read_surface(raw,100,np.array(row['pivotCm']))
faces=np.asarray(surface.faces)
tri=faces[:,:,:3]
form=Form(1,raw['slots'])

def face_key(q):
    return tuple(sorted(map(tuple,np.round(q,2))))
lookup={face_key(q):i for i,q in enumerate(tri)}

def authored_ids(builder,*args):
    src=Form(1,raw['slots'])
    builder(src,*args)
    return np.asarray([lookup.get(face_key(q[:,:3]),-1) for q in src.sheet.faces])

feet=authored_ids(vanes.bed)
blades=[authored_ids(vanes.blade,vanes.FIRST_FRONT+i*vanes.PITCH) for i in range(4)]
groups=pump.islands(tri)
def owned(indices):
    return np.isin(groups,np.unique(groups[indices[indices>=0]]))

def world(xy, height=0):
    x,depth=np.asarray(xy).T
    return np.stack([x,form.base(x)+depth,48.3+.0105*(x+745)-.27*depth+height],axis=-1)

def flatten(p):
    return np.stack([p[...,0],p[...,1]-form.base(p[...,0])],axis=-1)

def area(poly):
    return .5*sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))

def blade_contour(blade,height):
    # Intersect the installed foil itself; the folded root follows its cambered profile.
    xy=flatten(blade)
    z=blade[:,:,2]-(48.3+.0105*(xy[:,:,0]+745)-.27*xy[:,:,1]+height)
    links=defaultdict(set)
    for pts,dist in zip(xy[(z.max(1)>0)&(z.min(1)<0)],z[(z.max(1)>0)&(z.min(1)<0)]):
        hits=[]
        for i,j in ((0,1),(1,2),(2,0)):
            if dist[i]*dist[j]<0:
                p=pts[i]+(pts[j]-pts[i])*(dist[i]/(dist[i]-dist[j]))
                hits.append(tuple(np.round(p,5)))
        if len(hits)==2 and hits[0]!=hits[1]:
            a,b=hits;links[a].add(b);links[b].add(a)
    assert len(links)>32 and all(len(v)==2 for v in links.values())
    first=min(links);loop=[first];last=None
    while True:
        nxt=next(v for v in sorted(links[loop[-1]]) if v!=last)
        if nxt==first:break
        last=loop[-1];loop.append(nxt)
    assert len(loop)==len(links)
    poly=np.array(loop)
    return poly if area(poly)>0 else poly[::-1]

def offset(poly,width):
    dirs=io.norm(np.roll(poly,-1,axis=0)-poly)
    outward=np.column_stack([dirs[:,1],-dirs[:,0]])
    normals=io.norm(outward+np.roll(outward,1,axis=0))
    return poly+width*normals/np.maximum(.3,(normals*outward).sum(1))[:,None]

def simplify_section(poly,limit=.045):
    # A plane also cuts each quad's diagonal. Retain only the corners that
    # contribute to its silhouette, checking all original samples on each chord.
    ids=list(range(len(poly)))
    while len(ids)>5:
        errors=[]
        for n,k in enumerate(ids):
            i,j=ids[n-1],ids[(n+1)%len(ids)]
            q=poly[np.arange(i,j if i<j else j+len(poly)+1)%len(poly)]-poly[i]
            edge=poly[j]-poly[i]
            errors.append(np.max(np.abs(q[:,0]*edge[1]-q[:,1]*edge[0]))/np.linalg.norm(edge))
        n=int(np.argmin(errors))
        if errors[n]>limit:break
        ids.pop(n)
    return poly[ids]

def boundary():
    # A swept-back blank, rounded front corners and enough room for the four collars.
    pts=[]
    for x,d,r,begin in [(-743.65,-48,5,180),(-481,-47,6,270),(-482,3.0,7.5,0),(-743.65,5.5,5,90)]:
        for a in np.linspace(begin,begin+90,9):
            cs,sn=np.cos(np.radians(a)),np.sin(np.radians(a))
            depth=d+sn*r
            sweep=.45*(9-depth) if x>-600 else .45*max(0,-depth-4)
            pts.append([x+cs*r+sweep,depth])
    pts.extend([[-748.65,0],[-748.65,-4]])
    return np.array(pts)

def inside(p,poly):
    x,y=p;a=poly;b=np.roll(poly,-1,axis=0)
    active=(a[:,1]>y)!=(b[:,1]>y)
    return np.count_nonzero(x<(b[active,0]-a[active,0])*(y-a[active,1])/(b[active,1]-a[active,1])+a[active,0])%2==1

cast,metal,well=(row['slots'].index(s) for s in (vanes.CAST,vanes.STEEL,vanes.WELL))
def face(part,pts,mat,hint):
    pts=np.asarray(pts)
    n=io.norm(np.cross(pts[1]-pts[0],pts[-1]-pts[0]))
    if n@hint<0:n=-n
    uv=pts[:,np.argsort(abs(n))[:2]]/80.
    part.add(np.column_stack([pts,np.tile(n,(len(pts),1)),uv,uv]),mat)

def band(part,a,b,mat,hint):
    for i in range(len(a)):
        j=(i+1)%len(a)
        pts=[a[i],a[j],b[j],b[i]]
        face(part,pts,mat,hint(i) if callable(hint) else hint)

def perforated(part,perimeter,holes,z,mat,up):
    loops=[perimeter,*holes];xy=np.vstack(loops)
    edges=[];first=0
    for loop in loops:
        for i in range(len(loop)):edges.append((first+i,first+(i+1)%len(loop)))
        first+=len(loop)
    pts,_,triangles,*_=delaunay_2d_cdt([Vector(p) for p in xy],edges,[],0,.000001)
    pts=np.array(pts)
    for t in triangles:
        q=pts[t,:];c=q.mean(0)
        if inside(c,perimeter) and not any(inside(c,h) for h in holes):
            face(part,world(q,z),mat,[0,0,up])

def build():
    dead=owned(feet);foil=[owned(b) for b in blades]
    assert dead.sum()==242 and all(not (dead&b).any() for b in foil)
    keep=~dead;sheet=io.Surface();per=boundary()
    # Punch the outer shoulder of each shallow die-formed collar directly into the sheet.
    rings=[simplify_section(blade_contour(tri[m],1.05)) for m in foil]
    widths=[.62,1.,1.,1.]
    holes=[offset(r,2.9*w) for r,w in zip(rings,widths)]
    assert all(inside(v,per) for h in holes for v in h)
    perforated(sheet,per,holes,0,cast,1)
    for r,h,w in zip(rings,holes,widths):
        # Light catches only the two narrow changes of slope on the root bead.
        loops=[world(h),world(offset(r,2.12*w),.18),world(offset(r,1.48*w),.94),
               world(offset(r,.95*w),1.20),world(offset(r,.18*w),1.20),world(offset(r,-.05),1.05)]
        for a,b,m in zip(loops,loops[1:],[cast,cast,metal,cast,cast]):band(sheet,a,b,m,[0,0,1])
        inner=offset(r,-.05)
        band(sheet,loops[-1],world(inner,-2.25),well,lambda i:world(r.mean(0))-world(r[i]))
    # The continuous outside edge rolls below the top and folds back under itself.
    loops=[world(per),world(offset(per,.85),-.38),world(offset(per,1.22),-1.15),
           world(offset(per,1.2),-2.05),world(offset(per,.70),-3.15),world(offset(per,-.18),-3.50),
           world(offset(per,-1.75),-3.50),world(offset(per,-2.1),-2.25)]
    for j,(a,b,mat) in enumerate(zip(loops,loops[1:],[cast,metal,metal,cast,cast,cast,well])):
        def normal(i):
            d=a[(i+1)%len(a)]-a[i]
            return [d[1],-d[0],np.linalg.norm(d[:2])*(.6 if j<2 else -1 if j>=4 else 0)]
        band(sheet,a,b,mat,normal)
    perforated(sheet,offset(per,-2.1),[offset(r,-.05) for r in rings],-2.25,well,-1)
    # Two discreet folded webs meet the actual sloping bay floor beneath the sheet.
    rest=pump.tree(tri[keep&~np.logical_or.reduce(foil)])
    supports=[]
    for x in (-717,-501):
        xy=np.array([[x,-38],[x+3.4,-38],[x+3.4,-10],[x,-10]])
        top=world(xy,-2.1);bottom=top.copy()
        for q in bottom:
            hit=rest.ray_cast(Vector(q),Vector((0,0,-1)),65)[0]
            assert hit is not None and q[2]-hit.z>5
            q[2]=hit.z-.4;supports.append(q.tolist())
        band(sheet,top,bottom,well,lambda i:top[i]-top.mean(0))
        face(sheet,bottom,well,[0,0,-1]);face(sheet,top,well,[0,0,1])
    old_pump=pump.read(pump.out/'fit.json')['keptTriangles']
    assert keep[old_pump:].all()
    extra=np.asarray(sheet.faces)[:,:,:3]
    hits=pump.tree(extra).overlap(pump.tree(tri[old_pump:]))
    assert not hits, ('pump interference',len(hits))
    mesh=io.Surface();mesh.faces=list(faces[keep])+sheet.faces
    mesh.slots=list(np.array(surface.slots)[keep])+sheet.slots
    io.HERE=out;out.mkdir(parents=True,exist_ok=True)
    io.ASSET=row['asset'].rsplit('/Meshes/',1)[0];io.ORIGINS[key]=np.array(row['pivotCm'])
    new=io.register(key,mesh,row['slotAssets'],list(raw['UV']),row['sha256'],{})
    exported=io.source.batch_models(out/new['fbx'],{key})[key]
    actual=io.read_surface(exported,100,io.ORIGINS[key])
    # Pair corners after FBX winding conversion and check the entire retained section.
    n=int(keep.sum());a=faces[keep];b=np.asarray(actual.faces[:n])
    ix=np.linalg.norm(a[:,:,None,:3]-b[:,None,:,:3],axis=3).argmin(2)
    b=np.take_along_axis(b,ix[:,:,None],axis=1)
    errors=np.abs(a-b).max((0,1))
    assert errors[:3].max()<.002 and errors[6:].max()<1e-5 and errors[3:6].max()<.003
    assert np.array_equal(actual.slots[:n],np.array(surface.slots)[keep]) and exported['slots']==raw['slots']
    new['orientationWitnessesLocalCm']=(extra[[7,len(extra)//2,-1],0]-io.ORIGINS[key]).tolist()
    (out/'manifest.json').write_text(json.dumps({'parts':{key:new}},indent=2))
    fit=dict(kept=n,removed=int(dead.sum()),added=len(extra),pumpTrianglesPreserved=len(tri)-old_pump,
             pumpCrossings=0,bladeTriangles=[int(m.sum()) for m in foil],maximumCornerErrorCm=float(errors[:3].max()),
             supportCorners=supports,roots=[len(r) for r in rings])
    (out/'fit.json').write_text(json.dumps(fit,indent=2));print(fit)

if __name__=='__main__':build()
