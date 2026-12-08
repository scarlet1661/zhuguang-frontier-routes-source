"""Press the boarding-side grille surround into the existing roof skin, in ship cm."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01FlushRoof985 import model as hull

source_dir = hull.evidence / 'K01RoofFair986/model'
out = hull.evidence / here.name / 'model'
row = json.loads((source_dir/'hatches.json').read_bytes())
source = source_dir / row['fbx']
assert sha256(source.read_bytes()).hexdigest() == row['sha256']
mesh = hull.io.source.batch_models(source, {hull.part})[hull.part]
faces = mesh['corners'].reshape(-1, 3)
points = (mesh['V']*hull.axis+hull.pivot)[faces]
normals = mesh['N'].reshape(-1, 3, 3)*[1,-1,1]
payload = np.concatenate([points, normals, *[uv.reshape(-1,3,2) for uv in mesh['UV'].values()]], axis=2)
centre = np.array([-278., 221.5])
outer = hull.io.stern.clipped(-443., -102., 75., 352., 28., 23.)


def edges(indices):
    found = Counter()
    for tri in faces[indices]:
        found.update(tuple(sorted((a,b))) for a,b in zip(tri, np.roll(tri,-1)))
    return {edge for edge,count in found.items() if count == 1}


def order(xy):
    return np.argsort(np.arctan2(xy[:,1]-centre[1], xy[:,0]-centre[0]))


def radius(loop, directions):
    a = loop - centre
    b = np.roll(a,-1,axis=0)-a
    outward = np.stack((b[:,1], -b[:,0]), axis=1)
    denom = directions @ outward.T
    dist = (a*outward).sum(1) / np.where(denom>1.e-9, denom, np.inf)
    return np.min(np.where(denom>1.e-9,dist,np.inf),axis=1)


def stock_paint(guide):
    # Original uncut roof provides actual paint coordinates even inside the old aperture.
    raw=hull.io.source.batch_models(hull.io.stern.STOCK,{hull.part})[hull.part]
    idx=hull.io.source.triangles(raw)
    vs=(raw['V']*hull.axis+hull.pivot)[raw['corners'][idx]]
    mats=np.repeat(raw['mat'],raw['sizes']-2)
    uv=np.concatenate([v[idx] for v in raw['UV'].values()],axis=2)
    crop=hull.io.stern.vent_outline(1)
    mask=(vs[:,:,:2].max(1)>=crop.min(0)).all(1)&(vs[:,:,:2].min(1)<=crop.max(0)).all(1)&(vs[:,:,2].max(1)>280)
    for i in np.flatnonzero(mask):
        poly,_=hull.section(np.column_stack((vs[i],uv[i])),crop)
        if poly is None:continue
        x,y,z=poly[:,:3].mean(0)
        if abs(z-hull.deck(x,y))<.25:
            guide.append((poly,mesh['slots'].index(raw['slots'][mats[i]])))


def make():
    # In the cumulative source the painted wall is one run between the port
    # cross ties and the dark gasket. The dark rim supplies its real boundary.
    start, end = 40658,41423
    assert np.all(mesh['mat'][start:end] == hull.ivory)
    seal = np.arange(end, end+247)
    assert np.all(mesh['mat'][seal] == mesh['slots'].index('K01_Graphite'))
    common = edges(np.arange(start,end)) & edges(seal)
    counts = Counter(i for edge in common for i in edge)
    assert len(counts)==57 and set(counts.values())=={2}
    inner_xyz = mesh['V'][list(counts)]*hull.axis+hull.pivot
    inner_xyz = inner_xyz[order(inner_xyz[:,:2])]
    lip = inner_xyz[:,:2]
    footprint = hull.io.stern.inset(hull.io.stern.vent_outline(1),11.3)
    assert np.max(abs(inner_xyz[:,2]-(374.-.063*(lip[:,0]+406)-.17*(lip[:,1]-113)))) < .003
    extra=hull.io.Surface(); keep=np.ones(len(points),bool); keep[start:end]=False
    mask=(points[:,:,:2].max(1)>=outer.min(0)).all(1)&(points[:,:,:2].min(1)<=outer.max(0)).all(1)
    mask &= (points[:,:,2].max(1)>281) & np.isin(mesh['mat'],[0,1,2,3,4,hull.ivory]) & keep
    skin_ids=np.flatnonzero(mask & (normals[:,:,2].mean(1)>.33))
    skin_tree=hull.tree(points[skin_ids])
    boundary=[]; trimmed=0;guide=[]
    for i in np.flatnonzero(mask):
        inside,rest=hull.section(payload[i],outer)
        if inside is None:continue
        x,y,z=inside[:,:3].mean(0)
        # Exclude undersides and vertical walls from the roof replacement.
        if inside[:,5].mean()<.33:continue
        hit,_,_,_=skin_tree.ray_cast(Vector((x,y,600)),Vector((0,0,-1)))
        if hit is None or abs(hit.z-z)>.02:continue
        if mesh['mat'][i]==hull.ivory and abs(z-hull.deck(x,y))>3.:continue
        keep[i]=False; trimmed+=1
        guide.append((inside[:,[0,1,2,6,7,8,9]],int(mesh['mat'][i])))
        for strip in rest:extra.add(strip,mesh['mat'][i])
        for a,b in zip(outer,np.roll(outer,-1,axis=0)):
            edge=b-a; uv=inside[:,:2]-a
            side=abs(edge[0]*uv[:,1]-edge[1]*uv[:,0])/np.linalg.norm(edge)
            boundary.extend(inside[side<.0001])
    boundary=np.array(boundary)
    assert len(boundary)>30
    # Insert exactly the split points of the existing shell around the weld.
    _,unique=np.unique(boundary[:,:2].round(4),axis=0,return_index=True)
    boundary=boundary[unique];boundary=boundary[order(boundary[:,:2])]
    rim=boundary[:,:2]
    for corner in outer:assert np.min(np.linalg.norm(rim-corner,axis=1))<.005
    # The present hull differs locally from the stock height field. Extend
    # that measured offset through the shoulder instead of snapping the weld.
    rim_angle=np.arctan2(rim[:,1]-centre[1],rim[:,0]-centre[0])
    rim_offset=boundary[:,2]-[hull.deck(x,y) for x,y in rim]
    # On the outboard side the original painted lip already meets the steep
    # roof at Y=338. A wider rise would expose the buried blue-grey substrate
    # above the neighbouring ivory shell. Finish the bend at that real join.
    formed_limit=hull.io.stern.clipped(-443.,-102.,75.,338.,28.,23.)
    def height(xy):
        delta=xy-centre; radial=np.linalg.norm(delta,axis=1); unit=delta/radial[:,None]
        inner_d=radius(footprint,unit); outer_d=radius(formed_limit,unit)
        t=np.clip((radial-inner_d)/(outer_d-inner_d),0,1)
        roof_z=[]
        for x,y in xy:
            hit,_,_,_=paint_tree.ray_cast(Vector((x,y,600)),Vector((0,0,-1)))
            roof_z.append(hit.z if hit is not None else hull.deck(x,y)+np.interp(np.arctan2(y-centre[1],x-centre[0]),rim_angle,rim_offset,period=2*np.pi))
        roof_z=np.array(roof_z)
        lip_z=374.-.063*(xy[:,0]+406)-.17*(xy[:,1]-113)
        # The deep side of the pitched roof needs more run than the shallow
        # side. A short rolled crest turns down to the unchanged black well.
        blend=t*t*(3.-2.*t)
        distance=(radial-inner_d)*(np.max(abs(unit),axis=1))
        u=np.clip(distance/5.,0,1)
        roll=.95*(1.-(1.-u)**2)*(1.-blend)
        return lip_z+(roof_z-lip_z)*blend+roll

    # Constrained contours run across the slope. Give the existing aperture
    # its original edge vertices; intermediate contours can be denser.
    coords=[];polys=[];constraints=[]
    for ring in (rim,lip):
        begin=len(coords);coords.extend(ring.tolist());polys.append(list(range(begin,len(coords))))
    # Register native paint island edges as triangulation constraints. A smoothed
    # shoulder must not turn into a new ivory patch in the original hull finish.
    stock_paint(guide)
    paint_tris=[];paint_slots=[]
    for poly,slot in guide:
        begin=len(coords);coords.extend(poly[:,:2].tolist());constraints.extend((begin+i,begin+(i+1)%len(poly)) for i in range(len(poly)))
        for j in range(1,len(poly)-1):
            tri=poly[[0,j,j+1]]
            if abs(np.linalg.det((tri[1:,:2]-tri[0,:2]).T))>1.e-5:
                paint_tris.append(tri);paint_slots.append(slot)
    painted=np.array(paint_tris);paint_tree=hull.tree(painted[:,:,:3]);inverse=np.linalg.inv(painted[:,1:,:2]-painted[:,:1,:2])
    # The original vent cut has no exposed substrate. Keep its rolled edge in
    # the painted finish of the original rim, with a continuous measured band.
    paint_edge=hull.io.stern.inset(hull.io.stern.vent_outline(1),-6.)
    begin=len(coords);coords.extend(paint_edge.tolist())
    constraints.extend((begin+i,begin+(i+1)%len(paint_edge)) for i in range(len(paint_edge)))
    begin=len(coords);coords.extend(formed_limit.tolist())
    constraints.extend((begin+i,begin+(i+1)%len(formed_limit)) for i in range(len(formed_limit)))
    corner_xy=np.vstack((outer,formed_limit,footprint,paint_edge))
    theta=np.unique(np.r_[np.arctan2(corner_xy[:,1]-centre[1],corner_xy[:,0]-centre[0]),np.linspace(-np.pi,np.pi,152,endpoint=False)])
    unit=np.stack((np.cos(theta),np.sin(theta)),axis=1)
    d0,d1=radius(footprint,unit),radius(formed_limit,unit)
    for t in (.018,.045,.085,.14,.22,.34,.48,.63,.77,.89,.96):
        ring=centre+(d0+(d1-d0)*t)[:,None]*unit
        begin=len(coords);coords.extend(ring.tolist());constraints.extend((begin+i,begin+(i+1)%len(ring)) for i in range(len(ring)))
    verts,_,ff,_,_,regions=delaunay_2d_cdt([Vector(v) for v in coords],constraints,polys,0,1e-5)
    xy=np.array([list(v) for v in verts]);z=height(xy);step=.04
    deriv=[(height(xy+v)-height(xy-v))/(2*step) for v in (np.array([step,0]),np.array([0,step]))]
    n=hull.io.norm(np.column_stack((-deriv[0],-deriv[1],np.ones(len(z)))))
    for sample in boundary:
        j=np.argmin(np.linalg.norm(xy-sample[:2],axis=1));z[j]=sample[2];n[j]=hull.io.norm(sample[3:6])
    for sample in inner_xyz:
        j=np.argmin(np.linalg.norm(xy-sample[:2],axis=1));z[j]=sample[2]
    payload_new=np.column_stack((xy,z,n,xy/70.,xy/70.)); strip_start=len(extra.faces)
    for face,owners in zip(ff,regions):
        if owners!=[0]:continue
        poly=payload_new[face].copy();mid=poly[:,:2].mean(0)
        ray=mid-centre; dist=np.linalg.norm(ray)
        if dist<radius(paint_edge,(ray/dist)[None,:])[0]:
            extra.add(poly,hull.ivory)
            continue
        _,_,k,_=paint_tree.ray_cast(Vector((*mid,600.)),Vector((0,0,-1)))
        if k is None: # A sliver on an existing clipping seam may round to its neighbour.
            _,_,k,miss=paint_tree.find_nearest(Vector((*mid,hull.deck(*mid))));assert miss<.20,(mid,miss)
        tex=painted[k];weights=(poly[:,:2]-tex[0,:2])@inverse[k]
        poly[:,6:]=tex[0,3:]+weights@(tex[1:,3:]-tex[0,3:])
        extra.add(poly,paint_slots[k])
    surface=np.array(extra.faces[strip_start:])[:,:,:3]
    # Every original lip point and cut shell point must land on the final metal.
    weld=hull.tree(surface)
    misses=[weld.find_nearest(Vector(p[:3]))[3] for p in [*boundary,*inner_xyz]]
    assert max(misses)<.006,max(misses)
    hull.write_mesh(keep,extra,src=source,raw=mesh,faces=faces,row=row,out=out)
    stat=dict(replacedCurb=end-start,sourceRoofTrianglesTrimmed=trimmed,keptTriangles=int(keep.sum()),
              formedTriangles=len(surface),gasketVertices=len(lip),roofJointVertices=len(rim),
              maxJointErrorCm=max(misses),side='starboard',baseOverlay='MAIN987',innerApertureMovedCm=0.)
    (out/'fit.json').write_text(json.dumps(stat,indent=2));print(stat,flush=True)


if __name__=='__main__':make()
