"""Close the E2-A pocket around its service end and brake the long shingle."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01ShoulderKeeper991 import model as a

io, key, normal = a.io, a.key, a.normal
out = a.pump.ev / here.name / 'model'
prior = a.pump.read(a.out/'manifest.json')['parts'][key]
fit = a.pump.read(a.out/'fit.json')
root = '/Game/K01Shoulder992'
alloy = root+'/MI_PumpSatin'
slope = lambda p: p[1]+23-.103*(p[0]-77)
ridge = lambda p: p[1]-.421*(p[0]-77)+3


def world(u,h,d):
    return a.centre + u*a.along + h*a.up + d*normal


def local(positions):
    delta=positions-a.centre
    return np.stack([delta@a.along,delta@a.up,delta@normal],axis=-1)


def reach(poly, ray):
    hits=[]
    for p,q in zip(poly,np.roll(poly,-1,axis=0)):
        line=np.column_stack((ray,p[:2]-q[:2]))
        if abs(np.linalg.det(line))<1e-8:
            continue
        r,t=np.linalg.solve(line,p[:2])
        if r>0 and -.000001<=t<=1.000001:
            hits.append((r,p+t*(q-p)))
    return min(hits,key=lambda s:s[0])


def wrap(mesh):
    # Interpolate the two original reveal edges in ship space. The closing return
    # crosses the deep face of that reveal by 0.6 cm around its complete perimeter.
    throat=a.shell.ring_scale(a.shell.mouth,6.4,5.1)
    back=a.shell.ring_scale(a.shell.mouth,18,10)
    ends=[a.form.place(*p,-2.4)*.61+a.form.place(*q,-58)*.39 for p,q in zip(throat,back)]
    rim=local(np.array(ends))
    angles=set(np.arange(0,360,2).tolist())
    angles.update(np.degrees(np.arctan2(p[1],p[0]))%360 for p in rim)
    rows=[]
    for angle in sorted(angles):
        direction=np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle))])
        r,p=reach(rim,direction)
        assert r>45
        outer=r+.6
        ring=[(41.4,-20.2),(41.4,-18.9),(43.75,-17.7),(43.75,-4.9),
              (44.15,-3.95),(44.95,-3.65)]
        # Extend a continuous painted blank under the cassette seams. At the sole
        # it turns immediately into the sill; far from the hub it sits behind the folds.
        for f in (.12,.34,.62,.86,1.):
            rr=44.95+f*(outer-44.95)
            d=np.interp(rr,[44.95,56,78,145,390],[-3.65,-6.7,-8.4,-23,-25])
            d=d*(1-f**5)+p[2]*f**5
            ring.append((rr,d))
        # The rear face follows the same dish so none of the pressed edges is open.
        ring.extend([(rr,d-1.45) for rr,d in ring[:4:-1]])
        ring.append((43.1,-20.9))
        rows.append([world(*(direction*rr),d) for rr,d in ring])
    rows=np.array(rows)
    for i,row in enumerate(rows):
        other=rows[(i+1)%len(rows)]
        for j in range(len(row)):
            k=(j+1)%len(row)
            p=np.array([row[j],other[j],other[k],row[k]])
            outward=np.cross(other[j]-row[j],row[k]-row[j])
            # Angle increases from longitudinal towards up, so outside faces
            # use the reversed cross product for this local coordinate system.
            hint=outward if np.dot(np.cross(a.along,a.up),normal)<0 else -outward
            a.old.face(mesh,p,a.graphite if j in (0,1,2) else a.frame,hint)
    return rim


def tile_pattern():
    def rad(t):
        r=52+27*max(0,np.cos(np.radians(t)))**1.5
        return (79-.08*t)/np.cos(np.radians(t)) if t<0 else r
    return a.clip(a.sector(-26,33.4,rad),lambda p:slope(p)-1.3)


def folded_tile(mesh):
    poly=tile_pattern()
    poly=poly if a.old.area(poly)>0 else poly[::-1]
    # Build a closed blank first; split the face, bevel, return and underside
    # at the very same brake stations. The previous long edge missed this vertex.
    inset=a.old.offset(poly,-1.2)
    base=[]
    def layer(points,h):
        return np.column_stack([points,np.full(len(points),h)])
    low=layer(poly,0)
    shoulder=layer(poly,1)
    high=layer(inset,2)
    for loop in (high,low):
        for ids in tessellate_polygon([[Vector((u,v,0)) for u,v,_ in loop]]):
            base.append((loop[list(ids)],normal if loop is high else -normal))
    for i in range(len(poly)):
        j=(i+1)%len(poly)
        tangent=poly[j]-poly[i]
        side=io.norm(a.along*tangent[1]-a.up*tangent[0])
        for p,q,hint in [(low,shoulder,side),(shoulder,high,side+normal)]:
            base.append((np.array([p[i],p[j],q[j]]),hint))
            base.append((np.array([p[i],q[j],q[i]]),hint))
    offsets=(-2.,0.,2.)
    def depth(p):
        u,h,level=p
        d=ridge(p)
        # Two broad planes with a narrow, rounded start of the brake at the ridge.
        lift=6.1+np.interp(d,[-200,-2,0,2,200],[-31.,-.31,-.10,-.46,-46.])
        return np.interp(level,[0,1,2],[-25,lift-1.15,lift])
    for tri,hint in base:
        pieces=[tri]
        for cut in offsets:
            divided=[]
            for piece in pieces:
                dist=[ridge(p)-cut for p in piece]
                if min(dist)<-1e-7 and max(dist)>1e-7:
                    divided.extend(a.clip(piece,lambda p,sg=s:sg*(ridge(p)-cut)) for s in (-1,1))
                else:
                    divided.append(piece)
            pieces=divided
        for piece in pieces:
            pts=np.array([a.xyz(p[:2],depth(p)) for p in piece])
            for i in range(1,len(pts)-1):
                if np.linalg.norm(np.cross(pts[i]-pts[0],pts[i+1]-pts[0]))>1e-5:
                    a.old.face(mesh,pts[[0,i,i+1]],a.frame,hint)
    return depth


def solid_edges(faces):
    edges=Counter()
    for t in np.asarray(faces)[:,:,:3].round(5):
        for p,q in zip(t,np.roll(t,-1,axis=0)):
            edges[tuple(sorted([tuple(p),tuple(q)]))]+=1
    return sum(v!=2 for v in edges.values())


def main():
    path=a.out/prior['fbx']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==prior['sha256']
    raw=io.source.batch_models(path,{key})[key]
    pivot=np.array(prior['pivotCm'])
    stock=io.read_surface(raw,100,pivot)
    faces=np.array(stock.faces)
    slots=np.array(stock.slots)
    start=fit['kept']
    index=np.arange(len(faces))-start
    groups=a.pump.islands(faces[start:,:,:3])
    # Frozen MAIN991 ordering. Check each complete mesh island before replacing it.
    for first,last in [(0,55),(56,663),(1000,1141),(1142,1167),(2540,4647)]:
        assert np.array_equal(np.flatnonzero(groups==groups[first]),np.arange(first,last+1))
    keep=(index<0)|((index>=664)&(index<1000))|((index>=1168)&(index<2540))
    shell=io.Surface()
    rim=wrap(shell)
    wrap_end=len(shell.faces)
    depth=folded_tile(shell)
    main_end=len(shell.faces)
    checks={'wrapBadEdges':solid_edges(shell.faces[:wrap_end]),'foldBadEdges':solid_edges(shell.faces[wrap_end:])}
    assert not any(checks.values()),checks
    # The lower tile now returns beneath the hub pocket down to the bottom lip.
    sill=a.clip(a.clip(a.perimeter,lambda p:p[0]-60-.28*(p[1]+44)),lambda p:-slope(p)-1.4)
    a.new=shell
    a.shell_plate(sill,lambda p:-1.6+.029*(p[1]+40),a.frame,.85,rear=-16)
    kept=faces[keep].copy()
    for lo,hi in [(1756,1952),(1952,2148)]:
        # Reseat the fasteners on the as-folded plane. Rotate about the head so
        # its rim bears on the sheet even on the steeper upper surface.
        which=(index[keep]>=lo)&(index[keep]<hi)
        chunk=kept[which]
        uv=local(chunk[:,:,:3])[...,:2]
        c=uv.mean(axis=(0,1))
        if not a.old.inside(c,tile_pattern()):
            continue
        delta=np.array([[depth((*p,2))-(2.9-.048*abs(p[1]-(.405*(p[0]-77)-3))) for p in t] for t in uv])
        chunk[:,:,:3]+=delta[:,:,None]*normal
        kept[which]=chunk
    mesh=io.Surface()
    mesh.faces=list(kept)+shell.faces
    mesh.slots=list(slots[keep])+shell.slots
    cap_at=len(mesh.faces)
    cp=index>=2540
    cap_faces=faces[cp]
    cap_slots=slots[cp].copy()
    # Only the outside disk and its narrow outer lip take the warm alloy.
    uvw=local(cap_faces[:,:,:3])
    warm=(index[cp]<=4647)&(uvw[:,:,2].min(1)>1.65)&np.isin(cap_slots,[a.cast,a.steel])
    cap_slots[warm]=len(prior['slots'])
    assert warm.sum()>500
    mesh.faces.extend(cap_faces)
    mesh.slots.extend(cap_slots.tolist())
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out
    io.ASSET=prior['asset'].rsplit('/Meshes/',1)[0]
    io.ORIGINS[key]=pivot
    mats={**prior['slotAssets'],'K01_PumpSatin':alloy}
    row=io.register(key,mesh,mats,list(raw['UV']),prior['sha256'],{})
    post=io.source.batch_models(out/row['fbx'],{key})[key]
    after=io.read_surface(post,100,pivot)
    protected=np.array(after.faces[:start])
    assert np.allclose(protected,faces[:start],atol=.002,rtol=0) and np.array_equal(after.slots[:start],slots[:start])
    assert post['slots']==list(mats)
    # Verify the exported liner's coverage, not just its front silhouette.
    first=len(kept)
    plate=np.array(after.faces[first:first+wrap_end])[:,:,:3]
    tree=a.pump.tree(plate)
    missed=0
    tested=0
    for deg in np.arange(.25,360,1):
        ray=np.array([np.cos(np.radians(deg)),np.sin(np.radians(deg))])
        travel,_=reach(rim,ray)
        for rr in (44.6,45.+(travel-45)*.5,travel-.4):
            spot=world(*(rr*ray),18)
            hit=tree.ray_cast(Vector(spot),Vector(-normal),100)[0]
            tested+=1
            missed+=int(hit is None)
            if hit is not None:
                dr=io.norm(normal+.30*a.along)
                oblique=tree.ray_cast(Vector(np.array(hit)+45*dr),Vector(-dr),60)[0]
                tested+=1
                missed+=int(oblique is None)
    checks.update(exportedWrapRays=tested,wrapMisses=missed,warmCapFaces=int(warm.sum()),
                  ridgePlanesAngleDeg=float(np.degrees(np.arctan(.155*np.hypot(1,.421))+np.arctan(.23*np.hypot(1,.421)))))
    assert missed==0,checks
    row['orientationWitnessesLocalCm']=(plate[[4,len(plate)//2,-2],0]-pivot).tolist()
    (out/'manifest.json').write_text(json.dumps({'parts':{key:row}},indent=2))
    (out/'fit.json').write_text(json.dumps(dict(kept=first,capStart=cap_at,centre=a.centre.tolist(),checks=checks),indent=2))
    print(row['triangles'],checks)


if __name__=='__main__':
    main()
