"""Extend the three installed tile blanks up to the pump seal and original latch."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01PumpCatch993 import model as prior
from K01ShoulderWrap992.model import solid_edges
a=prior.base
out=prior.ev/here.name/'model'
io,key=a.io,a.key
src=prior.out
def ridge(p):
    return p[1]-(.405*(p[0]-77)-3)
def joint(p):
    return p[1]+23-.103*(p[0]-77)

def clearance_radius(angle):
    rad=np.radians(angle)
    axis=np.array([np.cos(rad),np.sin(rad)])
    # The circular edge blends into a relief around the original catch foot.
    # It can run underneath the free yellow release tab.
    reach=45.1
    for t in np.linspace(-1,1,21):
        centre=np.array([48.+t,-16.+t*5])
        projected=axis@centre
        disc=7.1**2-(centre@centre-projected**2)
        if disc>=0 and projected>0:
            reach=max(reach,projected+np.sqrt(disc))
    if angle<0:
        reach=max(reach,41.2/axis[0])
    if angle>48:
        blend=np.clip((angle-48)/26,0,1)
        old=52+27*max(0,axis[0])**1.5
        reach+=(old-reach)*blend**2*(3-2*blend)
    return reach

def sector(start,end):
    # Use the installed reveal corners and a finer arc at the gasket / latch.
    angles=set(np.arange(start,end,1.25).tolist()+[end])
    angles.update(t for u,v in a.perimeter for t in [np.degrees(np.arctan2(v,u))] if start<t<end)
    outer=[];inner=[]
    for t in sorted(angles):
        ray=np.array([np.cos(np.radians(t)),np.sin(np.radians(t))])
        hits=[]
        for p,q in zip(a.perimeter,np.roll(a.perimeter,-1,axis=0)):
            m=np.column_stack((ray,p-q))
            if abs(np.linalg.det(m))<1.e-8:continue
            d,f=np.linalg.solve(m,p)
            if d>0 and -.000001<=f<=1.000001:hits.append(d)
        dist=min(hits)
        # Rays below the sill run out before reaching the right mounting foot.
        radius=clearance_radius(t)
        if dist<=radius:continue
        outer.append(ray*dist);inner.append(ray*radius)
    shape=a.cleaned(outer+inner[::-1])
    keep=[i for i,p in enumerate(shape) if abs(np.linalg.det(np.stack([p-shape[i-1],shape[(i+1)%len(shape)]-p])))>1e-6]
    return shape[keep]

def blank(mesh,outline,front,bevel,fold=False,*,gauge=None,breaks=()):
    poly=outline if a.old.area(outline)>0 else outline[::-1]
    def edge(p):
        return bevel(p) if callable(bevel) else bevel
    inset=a.old.offset(poly,-np.array([edge(p) for p in poly])[:,None])
    # Incorporate the bend in every loop before triangulation so the fold is
    # one continuous sheet through the bevel and the turned edge.
    strips=[]
    for i,p in enumerate(poly):
        j=(i+1)%len(poly)
        def at(pt,level):return [*pt,level]
        for l1,l2,s1,s2 in ((0,1,poly,poly),(1,2,poly,inset)):
            strips.append(np.array([at(s1[i],l1),at(s1[j],l1),at(s2[j],l2),at(s2[i],l2)]))
    def cut(f):
        pieces=[f]
        for boundary in ((ridge,) if fold else ())+tuple(breaks):
            divided=[]
            for piece in pieces:
                values=[boundary(p) for p in piece]
                if min(values)<-1e-7 and max(values)>1e-7:
                    divided.extend(a.clip(piece,lambda p,s=s:s*boundary(p)) for s in (1,-1))
                else:
                    divided.append(piece)
            pieces=divided
        return pieces
    def build(f,hint):
        for section in cut(f):
            for j in range(1,len(section)-1):
                tri=section[[0,j,j+1]]
                pos=[]
                for u,v,l in tri:
                    top=front((u,v))
                    rear=gauge((u,v),top) if gauge else np.interp(np.hypot(u,v),[93,120],[-4.1,-12])
                    pos.append(a.xyz((u,v),np.interp(l,[0,1,2],[rear,top-edge((u,v)),top])))
                if np.linalg.norm(np.cross(pos[1]-pos[0],pos[2]-pos[0]))>1e-5:
                    a.old.face(mesh,pos,a.frame,hint)
    for outline,level,direction in ((poly,0,-a.normal),(inset,2,a.normal)):
        for ids in tessellate_polygon([[Vector((*p,0)) for p in outline]]):
            build(np.column_stack([outline[list(ids)],np.full(3,level)]),direction)
    for i,f in enumerate(strips):
        vec=poly[(i//2+1)%len(poly)]-poly[i//2]
        side=io.norm(a.along*vec[1]-a.up*vec[0])
        build(f,side+a.normal*(.65 if i%2 else 0))

def main():
    row0=a.pump.read(src/'manifest.json')['parts'][key]
    f=src/row0['fbx']
    assert sha256(f.read_bytes()).hexdigest()==row0['sha256']
    fit=a.pump.read(src/'fit.json')
    raw=io.source.batch_models(f,{key})[key]
    pivot=np.array(row0['pivotCm'])
    stock=io.read_surface(raw,100,pivot)
    allfaces=np.array(stock.faces)
    n=fit['originalTriangles']
    # Identify the installed upper-right, long and lower tile by their actual
    # source geometry, not by selecting everything in a bounding box.
    captured=[]
    make=a.shell_plate
    def trace(*args,**kw):
        first=len(a.new.faces); make(*args,**kw)
        captured.append((first,len(a.new.faces)))
    a.new=io.Surface()
    a.shell_plate=trace
    try:a.build_pressing()
    finally:a.shell_plate=make
    ranges=[captured[i] for i in (4,5,6)]
    keep=np.arange(len(allfaces))<n
    for lo,hi in ranges:
        absolute=slice(fit['kept']+lo,fit['kept']+hi)
        assert np.allclose(allfaces[absolute,:,:3],np.array(a.new.faces[lo:hi])[:,:,:3],atol=.002,rtol=0)
        keep[absolute]=False
    pieces=io.Surface()
    first=[]
    plans=[(sector(34,76),lambda p:2.3-.012*p[1],1.05,False),
           (a.clip(sector(-57,33.4),lambda p:joint(p)-1.3),lambda p:2.9-.048*abs(ridge(p)),1.15,True),
           (a.clip(sector(-65,12),lambda p:-joint(p)-1.4),lambda p:-1.6+.029*(p[1]+40),.85,False)]
    for poly,height,bev,fold in plans:
        first.append(len(pieces.faces))
        blank(pieces,poly,height,bev,fold)
        assert solid_edges(pieces.faces[first[-1]:])==0,(first,solid_edges(pieces.faces[first[-1]:]))
    keep_rows=np.flatnonzero(keep)
    mesh=io.Surface()
    mesh.faces=list(allfaces[keep])+pieces.faces
    mesh.slots=np.asarray(stock.slots)[keep].tolist()+pieces.slots
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out;io.ASSET=row0['asset'].rsplit('/Meshes/',1)[0];io.ORIGINS[key]=pivot
    row=io.register(key,mesh,row0['slotAssets'],list(raw['UV']),row0['sha256'],{})
    prior.keep_corner_normals(out/row['fbx'],f,len(keep_rows),keep_rows)
    row['sha256']=sha256((out/row['fbx']).read_bytes()).hexdigest()
    back=io.read_surface(io.source.batch_models(out/row['fbx'],{key})[key],100,pivot)
    exported=np.asarray(back.faces)
    assert np.allclose(exported[:len(keep_rows)],allfaces[keep],rtol=0,atol=.002)
    assert np.array_equal(back.slots[:len(keep_rows)],np.asarray(stock.slots)[keep])
    new=exported[len(keep_rows):,:,:3]
    protector=a.pump.tree(new)
    cap=a.pump.tree(allfaces[fit['capStart']:n,:,:3])
    clashes=protector.overlap(cap)
    assert not clashes,clashes[:10]
    # Independent witnesses in the photographed bare strip, including below the toggle.
    for u,v in [(46,19),(50,28),(53,20),(68,8),(64,-16),(62,-31),(49,-39),(84,-39),(91,-36)]:
        assert protector.ray_cast(Vector(a.xyz((u,v),20)),Vector(-a.normal),45)[0] is not None,(u,v)
    row['orientationWitnessesLocalCm']=(new[[8,len(new)//2,-3],0]-pivot).tolist()
    report=dict(centre=fit['centre'],kept=len(keep_rows),sourceFacesRemoved=fit['addedKeeperTriangles'],
        tileRanges=ranges,replacedTileTriangles=len(pieces.faces),pumpIntersections=len(clashes),
        unchangedTriangles=len(keep_rows),witnessCount=9)
    (out/'manifest.json').write_text(json.dumps({'parts':{key:row}},indent=2))
    (out/'fit.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
