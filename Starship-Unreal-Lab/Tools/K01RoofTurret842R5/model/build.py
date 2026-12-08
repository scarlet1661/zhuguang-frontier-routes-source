"""Dress the visible cast cheek on the K-01 display model, in its R3 coordinates."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842R3.model import build as old

s = old.s
KEY = 'SM_K01Def_arm'


def face(p, depth):
    return np.column_stack((p[:,0], old.face_y(p)+depth, p[:,1]))


def traced(pixels, depth=0.):
    return old.onto(pixels, old.FACE_NORMAL, old.FACE_OFFSET+depth)[:,[0,2]]


def loops_of(triangles):
    edges = Counter()
    for tri in triangles:
        pts = [tuple(p) for p in tri[:,[0,2]].round(6)]
        edges.update(tuple(sorted((pts[i-1], pts[i]))) for i in range(3))
    links = defaultdict(set)
    for (a,b), n in edges.items():
        if n == 1:
            links[a].add(b)
            links[b].add(a)
    assert all(len(neighbours)==2 for neighbours in links.values())
    loops = []
    while links:
        start = next(iter(links))
        loop = [start]
        cur, following = start, min(links[start])
        while following != start:
            loop.append(following)
            cur, following = following, next(iter(links[following]-{cur}))
        for pt in loop:
            del links[pt]
        loops.append(np.array(loop))
    assert len(loops)==2
    return sorted(loops, key=lambda q: np.prod(np.ptp(q, axis=0)), reverse=True)


def ribbon(mesh, a, b, mat, *, radial=None, inward=False):
    """Join two contours. Rounded corners carry their normals into the next strip."""
    mid = (a+b)/2.
    raw = np.cross(np.roll(mid,-1,axis=0)-mid, (b-a + np.roll(b-a,-1,axis=0))*.5)
    if radial is None:
        facing = np.repeat(old.FACE_NORMAL[None,:], len(a), axis=0)
    else:
        r = (mid+np.roll(mid,-1,axis=0))*.5
        facing = np.column_stack((r[:,0]-radial[0], np.zeros(len(r)), r[:,2]-radial[1]))
        if inward:
            facing = -facing
    raw[(raw*facing).sum(axis=1)<0] *= -1
    normals = old.norm(raw)
    for i, n in enumerate(normals):
        j = (i+1)%len(a)
        first = old.norm(normals[i-1]+n) if n@normals[i-1]>.82 else n
        second = old.norm(normals[j]+n) if n@normals[j]>.82 else n
        v = np.array([a[i],a[j],b[j],b[i]])
        uv = v[:,[0,2]]/70.
        mesh.add(np.column_stack((v,[first,second,second,first],uv,uv)),mat)


def planar(mesh, loops, depth, mat):
    s.planar(mesh,loops,lambda q:face(q,depth),old.FACE_NORMAL,mat)


def smooth_profile(mesh, rings, mat, *, flat_start):
    normals = []
    flat = old.norm(old.FACE_NORMAL)
    for k,ring in enumerate(rings):
        if k==len(rings)-1 or (flat_start and k==0):
            normals.append(np.tile(flat,(len(ring),1)))
            continue
        tangential = old.norm(ring-np.roll(ring,1,axis=0))+old.norm(np.roll(ring,-1,axis=0)-ring)
        across = old.norm(rings[k+1]-ring)
        if k:
            across += old.norm(ring-rings[k-1])
        n = old.norm(np.cross(tangential,across))
        n[n@flat<0] *= -1
        normals.append(n)
    for k,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(a)):
            j = (i+1)%len(a)
            v = np.array([a[i],a[j],b[j],b[i]])
            n = [normals[k][i],normals[k][j],normals[k+1][j],normals[k+1][i]]
            uv = v[:,[0,2]]/70.
            mesh.add(np.column_stack((v,n,uv,uv)),mat)


def curved_flank(mesh, outer, lid, centre):
    # This long shallow pressed surface is part of the cheek itself. Its ends
    # taper towards the cap and the hatch; the uninterrupted perimeter is R3.
    shape = traced([(199.5,269),(203.0,260.5),(232.7,219.2),(237.3,214.8),
                    (240.9,217.1),(243.4,222.9),(239.0,237.7),
                    (226.4,255.5),(216.5,264.3),(203.3,270.7)])
    field = old.smooth_polygon(shape, 1.45)
    assert s.edge_clearance(field,outer)>.4
    assert not any(s.inside(p,lid) for p in field)
    assert np.linalg.norm(field-centre,axis=1).min()>14.7
    planar(mesh,[outer,lid,field],0.,s.OLIVE)
    c = field.mean(0)
    # Scale about the centre instead of offsetting the acute tips through
    # themselves. The deepest oval is displaced to make one light-catching flank.
    loops = []
    for scale, shift, depth in [(1.,0.,0.),(.95,.04,-.07),(.83,.16,-.46),
                                (.64,.30,-1.40),(.48,.42,-1.87),(.31,.48,-1.96)]:
        q = c+(field-c)*scale+np.array([shift,0.])
        loops.append(face(q,depth))
    smooth_profile(mesh,loops,s.OLIVE,flat_start=True)
    planar(mesh,[loops[-1][:,[0,2]]],-1.96,s.OLIVE)


def finishing_cap(mesh, centre):
    # Existing circular boundary; the crown now has a rolled shoulder and a
    # recessed dark reveal inside the outer metallic lip.
    levels = [(14.60,-.22,s.SEAM),(14.60,.48,s.SEAM),(14.28,1.13,s.METAL),
              (13.72,1.35,s.METAL),(13.24,1.31,s.RIM),(13.00,1.04,s.SEAM),
              (12.55,1.10,s.SEAM),(12.15,1.76,s.DARK),(11.40,2.55,s.DARK),
              (10.85,2.79,s.DARK),(8.8,3.08,s.DARK),(4.6,3.46,s.DARK)]
    rings = [face(s.ring2(r,64)+centre,h) for r,h,_ in levels]
    crown = 6
    for a,b,(_,_,mat) in zip(rings[:crown],rings[1:crown+1],levels[1:crown+1]):
        radial = centre if np.allclose(a[:,[0,2]],b[:,[0,2]]) else None
        ribbon(mesh,a,b,mat,radial=radial)
    smooth_profile(mesh,rings[crown:],s.DARK,flat_start=False)
    planar(mesh,[rings[-1][:,[0,2]]],3.46,s.DARK)


def cover(mesh, outline):
    # The painted lid comes proud of its dark seat while remaining below the face.
    rows = [(outline,0.),(s.inset(outline,.47),-.63),(s.inset(outline,.93),-.63),
            (s.inset(outline,1.16),-.25),(s.inset(outline,1.76),-.10)]
    for (a,ah),(b,bh),mat in zip(rows,rows[1:],(s.OLIVE,s.SEAM,s.RIM,s.OLIVE)):
        ribbon(mesh,face(a,ah),face(b,bh),mat)
    holes = []
    for p in traced([(187.2,308.4),(224.,276.)],-.10):
        levels = [(2.08,-.10,s.OLIVE),(1.79,-.42,s.RIM),(1.52,-.71,s.SEAM),
                  (1.38,-.71,s.DARK),(1.24,-.31,s.RIM)]
        rings = [face(s.ring2(r,28)+p,h) for r,h,_ in levels]
        holes.append(rings[0][:,[0,2]])
        assert s.edge_clearance(holes[-1],rows[-1][0])>.20
        for a,b,(_,_,mat) in zip(rings,rings[1:],levels[1:]):
            ribbon(mesh,a,b,mat)
        hexagon = s.ring2(.68,6,.25)+p
        planar(mesh,[rings[-1][:,[0,2]],hexagon],-.31,s.RIM)
        floor = s.ring2(.57,6,.25)+p
        ribbon(mesh,face(hexagon,-.31),face(floor,-1.13),s.DARK,radial=p,inward=True)
        planar(mesh,[floor],-1.13,s.SEAM)
    planar(mesh,[rows[-1][0],*holes],-.10,s.OLIVE)


def rolled_foot(v):
    # A local fillet only above the R3 contact line; both the footprint and its
    # immediate seating surface keep their original positions.
    v = v.copy()
    x,y,z = v[:,:3].T.copy()
    t = np.clip((z-old.SOLE-.50)/7.4,0.,1.)
    depth = old.face_y(v[:,[0,2]])-y
    k = np.clip(1.-depth/9.,0.,1.)
    bump = 1.45*np.sin(np.pi*t)**2
    rate = 1.45*np.pi/7.4*np.sin(2.*np.pi*t)
    active = (depth>0)&(depth<9.)
    v[:,1] += k*bump
    ny = v[:,4].copy()/(1.+active*bump/9.)
    v[:,3] -= ny*active*bump*.043/9.
    v[:,5] -= ny*(k*rate-active*bump*.24/9.)
    v[:,4] = ny
    v[:,3:6] = old.norm(v[:,3:6])
    return v


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    prior = json.loads((old.HERE/'manifest.json').read_bytes())['parts'][KEY]
    hashed = s.source.batch_models(old.HERE/prior['fbx'],{KEY})[KEY]
    from model import read_surface
    original = read_surface(hashed,100.,np.zeros(3))
    slots = prior['slots']
    source = [(poly,slots[k]) for poly,k in zip(original.faces,original.slots)]
    def depth(poly):
        return poly[:,1]-old.face_y(poly[:,[0,2]])
    def outer_face(poly,mat):
        return mat==s.OLIVE and abs(depth(poly)).max()<.00003 and poly[:,4].mean()>.8
    outer,lid = loops_of([p for p,m in source if outer_face(p,m)])
    centre = traced([(264,205.5)],2.8)[0]
    mesh = s.Part()
    for tri,mat in source:
        if outer_face(tri,mat):
            continue
        ds = depth(tri)
        xz = tri[:,[0,2]]
        if ds.min()>-.80 and s.inside(xz.mean(0),lid):
            continue
        if mat!=s.OLIVE and ds.min()>-.23 and np.linalg.norm(xz-centre,axis=1).max()<14.61:
            continue
        if tri[:,0].mean()<0 and ds.max()>-9 and tri[:,2].min()<old.SOLE+7.9:
            tri=rolled_foot(tri)
        mesh.add(tri,mat)
    curved_flank(mesh,outer,lid,centre)
    cover(mesh,lid)
    finishing_cap(mesh,centre)
    counts = Counter(mesh.slots)
    assert set(counts)==set(slots)
    mesh.slots = [slots.index(k) for k in mesh.slots]
    path = HERE/prior['fbx']
    exported = s.export_surface(KEY,mesh,np.zeros(3),slots,['UVMap','UV1'],path)
    data = s.source.batch_models(path,{KEY})[KEY]
    vertices = data['V']*[100.,-100.,100.]
    directions = [(-.7,.5,.68),(.9,-.67,.38),(-.21,-.43,-.78)]
    row = dict(prior,**exported,sectionTriangles=dict(counts),orientationWitnessesLocalCm=
               [vertices[(vertices@d).argmax()].round(6).tolist() for d in directions])
    (HERE/'manifest.json').write_text(json.dumps({'parts':{KEY:row}},indent=2),encoding='utf8')


if __name__=='__main__':
    main()
