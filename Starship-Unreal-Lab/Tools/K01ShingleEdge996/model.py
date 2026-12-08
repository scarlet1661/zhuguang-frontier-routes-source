"""Seat the five existing shoulder tiles to the folded frame at a consistent reveal."""
from pathlib import Path
import sys
from hashlib import sha256
import json

import numpy as np
from mathutils import Vector

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01ShingleWrap995 import model as previous

a, io, last, key = previous.a, previous.io, previous.last, previous.key
out = a.pump.ev / here.name / 'model'


def build_tiles(inner):
    # Use the actual folded throat at its narrowest depth, not a scaled tile outline.
    throat = a.to_uv(a.shell.ring_scale(a.shell.mouth, 6.4, 5.1))
    # The rear return leans forward at the aft jamb. Locate the working
    # clearance in the panel plane with the turned-back thickness included.
    form_depth = np.interp(throat[:,0],[-112,-70],[3.2,0.])
    working_throat=throat.copy()
    working_throat[:,0]+=form_depth
    rim = a.old.offset(working_throat, -1.65)

    def sector(lo, hi):
        # Cut parallel edges along each parting line. An angular gap fans out at the top.
        poly = np.vstack([previous.arc(rim, lo-2, hi+2),
                          previous.arc(inner, lo-2, hi+2)[::-1]])
        for angle, side in ((lo, 1), (hi, -1)):
            d = previous.polar(angle)
            poly = a.clip(poly, lambda p: side*(d[0]*p[1]-d[1]*p[0])-.40)
        return poly

    def slab_thickness(p, top):
        # The edge of this pressing turns back a short distance inside the jamb.
        return top-np.interp(np.hypot(*p), [67, 100], [1., 2.4])

    def bottom(p):
        u,v = p
        return np.interp(u, [53,110], [2.3, -1.6+.029*(v+40)])

    long_panel = a.clip(sector(-57,33.7), lambda p: last.joint(p)-.50)
    lower = a.clip(sector(230.3,372), lambda p: -previous.joint(p)-.50)
    plans = [
        ('left',sector(126.5,230.3),lambda p: np.interp(p[0],[-98,-48],[-1.9,2.3]),False,(-98,-48)),
        ('top',sector(76.5,126.5),lambda p: 2.3-.012*p[1],False,()),
        ('top right',sector(33.7,76.5),lambda p: 2.3-.012*p[1],False,()),
        ('right',long_panel,lambda p: 2.9-.048*abs(last.ridge(p)),True,()),
        ('bottom',lower,bottom,False,(53,110))]
    mesh = io.Surface()
    divisions = []
    for name, poly, front, fold, stations in plans:
        lo = len(mesh.faces)
        last.blank(mesh,poly,front,lambda p: np.interp(np.hypot(*p),[60,105],[.38,.70]),
                   fold,gauge=slab_thickness,breaks=[lambda p,x=x:p[0]-x for x in stations])
        assert last.solid_edges(mesh.faces[lo:]) == 0, name
        divisions.append([name,lo,len(mesh.faces)])
    return mesh, divisions, rim, inner, working_throat


def run(source_dir=previous.out, aperture=previous.inner_edge):
    row = a.pump.read(source_dir/'manifest.json')['parts'][key]
    fit = a.pump.read(source_dir/'fit.json')
    n = fit['kept']
    f = source_dir/row['fbx']
    assert sha256(f.read_bytes()).hexdigest() == row['sha256']
    pivot = np.array(row['pivotCm'])
    raw = io.source.batch_models(f,{key})[key]
    old = io.read_surface(raw,100,pivot)
    source = np.asarray(old.faces)
    tiles,divisions,rim,inner,throat = build_tiles(aperture())
    mesh = io.Surface()
    mesh.faces = list(source[:n])+tiles.faces
    mesh.slots = list(old.slots[:n])+tiles.slots
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out
    io.ASSET=row['asset'].rsplit('/Meshes/',1)[0]
    io.ORIGINS[key]=pivot
    new=io.register(key,mesh,row['slotAssets'],list(raw['UV']),row['sha256'],{})
    dest=out/new['fbx']
    last.prior.keep_corner_normals(dest,f,n)
    new['sha256']=sha256(dest.read_bytes()).hexdigest()
    decoded=io.source.batch_models(dest,{key})[key]
    check=io.read_surface(decoded,100,pivot)
    assert np.array_equal(check.slots[:n],old.slots[:n])
    assert np.allclose(check.faces[:n],old.faces[:n],atol=.002,rtol=0)
    assert np.array_equal(decoded['N'].reshape(-1,3,3)[:n],raw['N'].reshape(-1,3,3)[:n])
    skin=np.asarray(check.faces)[n:,:,:3]
    metal=a.pump.tree(skin)
    old_cap=a.pump.read(last.src/'fit.json')
    ncap=old_cap['originalTriangles']-old_cap['capStart']
    assert not metal.overlap(a.pump.tree(source[n-ncap:n,:,:3]))
    # Actual shell surface: collect only the installed rolled lip and visible throat.
    form=a.shell.Form(1,raw['slots'])
    form.rim()
    lookup={tuple(sorted(map(tuple,np.round(tri[:,:3],2)))):i for i,tri in enumerate(source[:n])}
    frame_ids=[]
    for tri in form.sheet.faces:
        i=lookup.get(tuple(sorted(map(tuple,np.round(np.asarray(tri)[:,:3],2)))))
        if i is not None:frame_ids.append(i)
    assert len(frame_ids)>=35, len(frame_ids)
    frame_tree=a.pump.tree(source[frame_ids,:,:3])
    touches=metal.overlap(frame_tree)
    if touches:
        examples=[(int(i),int(frame_ids[j]),np.round(skin[i].mean(0),1).tolist(),
                   np.round(source[frame_ids[j],:,:3],1).tolist()) for i,j in touches[::max(1,len(touches)//4)]]
        raise ValueError(('Tile edge contacts existing frame',len(touches),
                          'prior overlaps',len(a.pump.tree(source[n:,:,:3]).overlap(frame_tree)),examples))
    gaps=[]
    for p,q,r in zip(throat,np.roll(throat,-1,axis=0),rim):
        edge=q-p
        gaps.append(abs(np.linalg.det(np.stack([edge,r-p])))/np.linalg.norm(edge))
    assert np.allclose(gaps,1.65,atol=.002)
    misses=[]
    for t in np.arange(.25,360,.5):
        d=previous.polar(t)
        ri,ro=(previous.radius(poly,d) for poly in (inner,rim))
        point=d*(ri+min(1.7,(ro-ri)*.5))
        if metal.ray_cast(Vector(a.xyz(point,22)),Vector(-a.normal),42)[0] is None:
            misses.append(float(t))
            assert min(abs((t-s+180)%360-180) for s in [33.7,76.5,126.5,230.3])<1.2 or (point[0]>0 and abs(last.joint(point))<1.0),t
    new['orientationWitnessesLocalCm']=(skin[[2,len(skin)//2,-3],0]-pivot).tolist()
    stats=dict(centre=fit['centre'],kept=n,added=len(skin),divisions=divisions,
               unchangedCornerNormals=3*n,frameTrianglesCompared=len(set(frame_ids)),
               frameIntersections=0,pumpIntersections=0,frameSetbackCm=gaps,
               angularSamples=720,partingLineDegrees=misses)
    (out/'manifest.json').write_text(json.dumps({'parts':{key:new}},indent=2))
    (out/'fit.json').write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats))

if __name__=='__main__':
    run()
