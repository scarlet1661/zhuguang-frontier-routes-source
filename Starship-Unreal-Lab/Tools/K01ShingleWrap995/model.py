"""Extend the installed shoulder tiles around the entire pump, including below it."""
from hashlib import sha256
from pathlib import Path
import sys
import json
import numpy as np
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleReach994 import model as last
a,io,key=last.a,last.io,last.key
out=a.pump.ev/here.name/'model'

def polar(deg):
    t=np.deg2rad(deg)
    return np.stack([np.cos(t),np.sin(t)],axis=-1)

def inner_edge():
    # Common tangents join the circular gasket to the two original pin bosses.
    # The mounting feet sit behind the lower skin. They need no visible cutout.
    circle=polar(np.arange(0,360,1.25))
    samples=[45.1*circle]
    for centre in [(-43,11),(48,-16)]:
        for sign in (-1,1):
            samples.append(centre+sign*np.array([1,5])+6.45*circle)
    points=np.vstack(samples)
    ids=convex_hull_2d([Vector(p) for p in points])
    return points[list(ids)]

def radius(poly,ray):
    p=poly
    d=np.roll(poly,-1,axis=0)-poly
    den=ray[0]*d[:,1]-ray[1]*d[:,0]
    valid=np.abs(den)>1e-10
    den=np.where(valid,den,1.)
    distance=(p[:,0]*d[:,1]-p[:,1]*d[:,0])/den
    t=(p[:,0]*ray[1]-p[:,1]*ray[0])/den
    return distance[valid&(t>=-1e-7)&(t<=1+1e-7)&(distance>0)].min()

def arc(poly,t0,t1):
    deg=(np.rad2deg(np.arctan2(poly[:,1],poly[:,0]))-t0)%360+t0
    idx=np.flatnonzero((deg>t0+1e-6)&(deg<t1-1e-6))
    end=polar([t0,t1])
    return np.vstack([end[0]*radius(poly,end[0]),poly[idx[np.argsort(deg[idx])]],
                      end[1]*radius(poly,end[1])])

def sector(inner,t0,t1):
    return np.vstack([arc(a.perimeter,t0,t1),arc(inner,t0,t1)[::-1]])

def joint(p):
    u,v=p[:2]
    return last.joint(p) if u>=0 else v+23+.103*77+.50*u

def build(inner):
    mesh=io.Surface()
    # Preserve the other ends, existing fasteners and the long shoulder crease.
    # A 1-cm formed sheet near the pump clears both feet and bolt heads.
    def back(p,h):
        return h-np.interp(np.hypot(*p),[67,100,140],[1.0,6.5,13])
    def left(p):
        return np.interp(p[0],[-98,-48],[-1.9,2.3])
    def bottom(p):
        u,v=p
        far=-1.6+.029*(v+40)
        return np.interp(u,[53,110],[2.3,far])
    def gap(p):
        return np.interp(p[0],[56,105],[.45,1.30])
    plans=[
        ('left',sector(inner,127,230),left,1.0,False,(-98,-48)),
        ('top',sector(inner,77,126),lambda p:2.3-.012*p[1],1.05,False,()),
        ('top right',sector(inner,34,76),lambda p:2.3-.012*p[1],1.05,False,()),
        ('right',a.clip(sector(inner,-57,33.4),lambda p:last.joint(p)-gap(p)),
         lambda p:2.9-.048*abs(last.ridge(p)),1.15,True,()),
        ('bottom',a.clip(sector(inner,230.6,372),lambda p:-joint(p)-gap(p)),bottom,.85,False,(53,110))]
    divisions=[]
    for name,poly,height,outer_bevel,crease,stations in plans:
        lo=len(mesh.faces)
        # At six o'clock there is just 1.6 cm between gasket and sill.
        def bevel(p):
            return np.interp(np.hypot(*p),[63,99],[.38,outer_bevel])
        cuts=[lambda p,x=x:p[0]-x for x in stations]
        last.blank(mesh,poly,height,bevel,crease,gauge=back,breaks=cuts)
        bad=last.solid_edges(mesh.faces[lo:])
        assert bad==0,(name,bad)
        divisions.append([name,lo,len(mesh.faces)])
    return mesh,divisions

def run():
    old=last.out
    row=a.pump.read(old/'manifest.json')['parts'][key]
    fit=a.pump.read(old/'fit.json')
    f=old/row['fbx']
    assert sha256(f.read_bytes()).hexdigest()==row['sha256']
    pivot=np.array(row['pivotCm'])
    raw=io.source.batch_models(f,{key})[key]
    src=io.read_surface(raw,100,pivot)
    faces=np.asarray(src.faces)
    # MAIN994 retained the upper and left tile in place and appended the other three.
    # Identify the two retained ranges from their source construction and match all corners.
    runs=[]
    original=a.shell_plate
    def traced(*args,**kwargs):
        start=len(a.new.faces);original(*args,**kwargs);runs.append((start,len(a.new.faces)))
    a.new=io.Surface()
    a.shell_plate=traced
    try:a.build_pressing()
    finally:a.shell_plate=original
    keep=np.arange(len(faces))<fit['unchangedTriangles']
    keep_count=a.pump.read(a.out/'fit.json')['kept']
    for lo,hi in runs[2:4]:
        s=slice(keep_count+lo,keep_count+hi)
        assert np.allclose(faces[s,:,:3],np.asarray(a.new.faces[lo:hi])[:,:,:3],rtol=0,atol=.002)
        keep[s]=False
    inner=inner_edge()
    tiles,divisions=build(inner)
    ids=np.flatnonzero(keep)
    surface=io.Surface()
    surface.faces=list(faces[keep])+tiles.faces
    surface.slots=np.asarray(src.slots)[keep].tolist()+tiles.slots
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out;io.ASSET=row['asset'].rsplit('/Meshes/',1)[0];io.ORIGINS[key]=pivot
    new=io.register(key,surface,row['slotAssets'],list(raw['UV']),row['sha256'],{})
    last.prior.keep_corner_normals(out/new['fbx'],f,len(ids),ids)
    new['sha256']=sha256((out/new['fbx']).read_bytes()).hexdigest()
    target=io.read_surface(io.source.batch_models(out/new['fbx'],{key})[key],100,pivot)
    result=np.asarray(target.faces)
    assert np.allclose(result[:len(ids)],faces[keep],rtol=0,atol=.002)
    assert np.array_equal(target.slots[:len(ids)],np.asarray(src.slots)[keep])
    metal=result[len(ids):,:,:3]
    tree=a.pump.tree(metal)
    cap_src=a.pump.read(last.src/'fit.json')
    ncap=cap_src['originalTriangles']-cap_src['capStart']
    end=fit['unchangedTriangles']
    fittings=a.pump.tree(faces[end-ncap:end,:,:3])
    overlaps=tree.overlap(fittings)
    assert not overlaps,[(next(d[0] for d in divisions if d[1]<=i<d[2]),j) for i,j in overlaps[:12]]
    # Probe the actual exported steel just outside the seal. At the narrow sill
    # put the probe halfway across the remaining metal; count the parting lines separately.
    missed=[]
    for t in np.arange(.25,360,.5):
        direction=polar(t)
        ri=radius(inner,direction); ro=radius(a.perimeter,direction)
        uv=direction*(ri+min(1.7,(ro-ri)*.5))
        hit=tree.ray_cast(Vector(a.xyz(uv,22)),Vector(-a.normal),42)[0]
        if hit is None:
            in_radial=any(abs((t-s+180)%360-180)<.72 for s in [33.7,76.5,126.5,230.3])
            in_lower=uv[0]>0 and abs(last.joint(uv))<1.45
            assert in_radial or in_lower,(t,uv,ro-ri)
            missed.append(t)
    assert len(missed)<=14,missed
    for p in [(0,46.5),(0,-46.0),(-33,-39),(34,-39),(-50,0),(52,0)]:
        assert tree.ray_cast(Vector(a.xyz(p,22)),Vector(-a.normal),42)[0] is not None,p
    for p in [(-43,11),(48,-16),(0,0)]:
        assert tree.ray_cast(Vector(a.xyz(p,22)),Vector(-a.normal),42)[0] is None,p
    new['orientationWitnessesLocalCm']=(metal[[4,len(metal)//2,-3],0]-pivot).tolist()
    stats=dict(centre=cap_src['centre'],kept=len(ids),divisions=divisions,added=len(metal),pumpIntersections=len(overlaps),
               angularSamples=720,partingLineDegrees=missed,materialHits=720-len(missed))
    (out/'manifest.json').write_text(json.dumps({'parts':{key:new}},indent=2))
    (out/'fit.json').write_text(json.dumps(stats,indent=2))
    print(stats)
if __name__=='__main__':run()
