"""Fit the E2-A pressing and service cap into the installed shoulder reveal."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01LouvreSeat990 import model as old
from K01Shoulder836.model import build as shell

io, pump, key = old.io, old.pump, old.key
out = pump.ev / here.name / 'model'
row = pump.read(old.out / 'manifest.json')['parts'][key]
form = old.form
centre = form.place(-792, 66, 0)
along, normal, up = pump.forward, pump.outer, pump.up
new = io.Surface()
sage, frame, graphite, ochre, cast, steel = 2, 3, 4, 5, 7, 8


def xyz(uv, depth):
    u, v = np.asarray(uv).T
    x = centre[0] + along[0] * u
    return np.stack((x + normal[0]*depth, form.base(x) + normal[1]*depth,
                     centre[2] + v + np.zeros_like(x)), axis=-1)


def to_uv(pattern):
    p = np.array([form.place(x, v, 0) for x, v in pattern])
    return np.column_stack(((p[:, 0]-centre[0])/along[0], p[:, 2]-centre[2]))


def cleaned(points):
    p = np.array(points, dtype=float)
    return p[np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1) > 1e-6]


def clip(poly, signed):
    result = []
    for a, b in zip(np.roll(poly, 1, axis=0), poly):
        da, db = signed(a), signed(b)
        if (da < 0) != (db < 0):
            result.append(a + (b-a)*da/(da-db))
        if db >= 0:
            result.append(b)
    return cleaned(result) if result else np.empty((0, 2))


def triangulate(poly, depth, material, outward):
    if len(poly) < 3:
        return
    vectors = [Vector((p[0], p[1], 0)) for p in poly]
    for ids in tessellate_polygon([vectors]):
        q = poly[list(ids)]
        old.face(new, xyz(q, np.array([depth(p) for p in q])), material, outward)


def shell_plate(poly, height, material, bevel=.85, crease=None, rear=-12):
    if old.area(poly) < 0:
        poly = poly[::-1]
    inset = old.offset(poly, -bevel)
    loops = [xyz(poly, rear), xyz(poly, np.array([height(p)-bevel for p in poly])),
             xyz(inset, np.array([height(p) for p in inset]))]
    for j, (a, b) in enumerate(zip(loops, loops[1:])):
        for i in range(len(a)):
            k = (i+1) % len(a)
            tangent = poly[k] - poly[i]
            side = along*tangent[1] - up*tangent[0]
            old.face(new, [a[i], a[k], b[k], b[i]], material,
                     io.norm(side) + normal*(.85 if j else 0))
    if crease:
        triangulate(clip(inset, crease), height, material, normal)
        triangulate(clip(inset, lambda p: -crease(p)), height, material, normal)
    else:
        triangulate(inset, height, material, normal)
    triangulate(poly, lambda p: rear, material, -normal)


perimeter = to_uv(shell.ring_scale(shell.mouth, 10, 7.7))


def sector(first, last, radius):
    # Include each actual rim corner as well as every point of the circular return.
    angles = list(np.linspace(first, last, int((last-first)/4)+2))
    for p in perimeter:
        a = np.degrees(np.arctan2(p[1], p[0]))
        for offset in (-360, 0, 360):
            if first < a+offset < last:
                angles.append(a+offset)
    outer, inner = [], []
    for a in sorted(set(angles)):
        radians = np.radians(a)
        axis = np.array([np.cos(radians), np.sin(radians)])
        hits = []
        for p, q in zip(perimeter, np.roll(perimeter, -1, axis=0)):
            matrix = np.column_stack((axis, p-q))
            if abs(np.linalg.det(matrix)) < 1e-8:
                continue
            distance, t = np.linalg.solve(matrix, p)
            if distance > 0 and -.00001 <= t <= 1.00001:
                hits.append(distance)
        reach = min(hits)
        outer.append(axis*reach)
        inner.append(axis*min(radius(a), reach-1.2))
    # Remove redundant points along each straight outside edge before inset/bevel.
    poly = cleaned(outer + inner[::-1])
    ids = [i for i,p in enumerate(poly) if abs(np.linalg.det(
        np.stack([p-poly[i-1], poly[(i+1)%len(poly)]-p]))) > .0001]
    return poly[ids]


def disc(u, v, profile, materials, count=56):
    a = np.arange(count)*2*np.pi/count
    ring = np.column_stack((np.cos(a), np.sin(a)))
    rows = [xyz(np.array([u,v])+r*ring, d) for r,d in profile]
    pump.Pump(new, None).walls(rows, materials, cap_start=True, cap_end=True)


def rounded_bar(a, b, width, near, far, material, bevel=.5):
    a,b = np.array(a),np.array(b)
    direction = io.norm(b-a)
    cross = np.array([-direction[1],direction[0]])
    ends = []
    for point, flip in ((b,1),(a,-1)):
        for t in np.linspace(-np.pi/2,np.pi/2,9):
            ends.append(point+width/2*flip*(np.cos(t)*direction+np.sin(t)*cross))
    shell_plate(np.array(ends), lambda p: far, material, bevel, rear=near)


def build_pressing():
    # The rear liner turns back into the existing reveal all around its perimeter.
    shell_plate(to_uv(shell.ring_scale(shell.mouth,7.8,5.7)),lambda p:-13,graphite,.7,rear=-19)
    # Shallow pump pocket behind the three removable tiles. Its inner lip surrounds
    # the casting while the flat skirt closes the gap beside the two mounting feet.
    # A rolled dark gasket remains visible between the pocket and the metal cap.
    inner=np.array([[r*np.cos(t),r*np.sin(t)] for t in np.linspace(np.pi,0,49)
                    for r in [44.7]])
    outer_ring=inner*np.array([1.88,1.44])
    pocket=np.vstack([[outer_ring[0,0],-46],outer_ring,[outer_ring[-1,0],-46],
                      [inner[-1,0],-46],inner[::-1],[inner[0,0],-46]])
    shell_plate(pocket,lambda p:-6.3,frame,.65,rear=-15)
    radius = lambda a: 52 + 27*max(0,np.cos(np.radians(a)))**1.5
    # Blank off the former hose; its edge follows the cap at the top and its foot below.
    left = sector(127,230,lambda a: 51 if a<180 else 51/max(.4,-np.cos(np.radians(a))))
    shell_plate(left,lambda p:-1.9,frame,1.0)
    for start,end in ((77,126),(34,76)):
        shell_plate(sector(start,end,radius),lambda p:2.3-.012*p[1],frame,1.05)
    # A sloping lower edge separates the long pressing from the independently folded sill.
    slope = lambda p: p[1] - (-23+.103*(p[0]-77))
    def long_radius(angle):
        if angle<0:
            return (radius(0)-.08*angle)/np.cos(np.radians(angle))
        return radius(angle)
    main = clip(sector(-26,33.4,long_radius),lambda p:slope(p)-1.3)
    ridge = lambda p: p[1]-(.405*(p[0]-77)-3)
    height = lambda p: 2.9-.048*abs(ridge(p))
    shell_plate(main,height,frame,1.15,crease=ridge)
    sill = clip(clip(perimeter,lambda p:p[0]-96-.65*(p[1]+43)),lambda p:-slope(p)-1.4)
    shell_plate(sill,lambda p:-1.6+.029*(p[1]+40),frame,.85)
    panel_tree=pump.tree(np.array(new.faces)[:,:,:3])
    for u,v in [(-42,87),(14,110),(71,56),(175,93),(315,20),(128,-36),(303,-9)]:
        # Only place a fastener where a face actually exists underneath it.
        hits=[panel_tree.ray_cast(Vector(xyz((u+du,v+dv),25)),Vector(-normal),60)[0]
              for du,dv in [(0,0),(-3,0),(3,0),(0,-3),(0,3)]]
        if any(hit is None for hit in hits):
            continue
        depths=np.array([np.dot(np.array(hit)-xyz((u,v),0),normal) for hit in hits])
        depth=depths[0]
        if depth<-5 or np.ptp(depths)>.65:
            continue
        disc(u,v,[(2.25,depth-.15),(2.25,depth+.30),(1.8,depth+.55)],(graphite,cast),16)
        rounded_bar((u-.68,v-.30),(u+.68,v+.30),.40,depth+.45,depth+.65,graphite,.08)


def build_cap():
    disc(0,0,[(42,-18),(43,-10),(43,-1),(42,0),(40.8,.2),(40.4,1.3),
              (39.7,2.4),(38.8,2.8),(38.2,1.8),(37.7,2.2),(35,3.2),(20,3.8)],
         [graphite,graphite,cast,graphite,steel,steel,steel,cast,cast,cast,cast],88)
    # A pair of cheeks secures the hinge pin, with a hooked receiver at the other end.
    for u,v in [(-43,11),(48,-16)]:
        rounded_bar((u-1,v-5),(u+1,v+5),10,-14,3.9,cast)
        disc(u,v,[(4.6,3.4),(4.6,6.3),(3.8,7.1)],(graphite,steel),28)
    for u in (-33,34):
        shell_plate(np.array([(u-5,-45),(u+5,-45),(u+6,-29),(u,-24),(u-6,-30)]),
                    lambda p:-.4,cast,.6,rear=-15)
        disc(u,-39,[(2.65,-.65),(2.65,.75),(2.1,1.1)],(graphite,steel),20)
    rounded_bar((-43,13),(46,-15),10.0,4.0,5.75,graphite,.85)
    for delta in (-4.35,4.35):
        rounded_bar((-42,13+delta),(46,-15+delta),1.8,5.45,6.7,steel,.45)
    rounded_bar((30,-10.5),(49,-16.8),7.8,5.9,8.1,cast,.9)
    rounded_bar((48,-16.6),(53,-18.1),7.7,6.3,8.45,ochre,.8)


def main():
    source=old.out/row['fbx']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256']
    raw=io.source.batch_models(source,{key})[key]
    surface=io.read_surface(raw,100,np.array(row['pivotCm']))
    indices=np.arange(len(old.tri))
    legacy=indices >= pump.read(pump.out/'fit.json')['keptTriangles']
    # MAIN981 retained the upper half of the pipe cut at z=85. Identify it at its actual joint.
    pts=old.tri
    ring=(abs(pts[:,:,2]-85)<.002)&(abs(np.linalg.norm(pts[:,:,:2]-pump.start[:2],axis=2)-22.5)<.08)
    upper=(ring.any(1))&~legacy
    assert upper.any()
    legacy |= old.owned(np.flatnonzero(upper))
    for ids in [*old.blades,old.authored_ids(old.vanes.retainer)]:
        legacy |= old.owned(ids)
    prior_keep=~old.owned(old.feet)
    keep=np.r_[~legacy[prior_keep],np.zeros(len(surface.faces)-prior_keep.sum(),bool)]
    build_pressing()
    cap_first=len(new.faces)
    build_cap()
    kept=np.array(surface.faces)[keep]
    mesh=io.Surface()
    mesh.faces=list(kept)+new.faces
    mesh.slots=list(np.array(surface.slots)[keep])+new.slots
    io.HERE=out
    out.mkdir(parents=True,exist_ok=True)
    io.ASSET=row['asset'].rsplit('/Meshes/',1)[0]
    io.ORIGINS[key]=np.array(row['pivotCm'])
    updated=io.register(key,mesh,row['slotAssets'],list(raw['UV']),row['sha256'],{})
    check=io.source.batch_models(out/updated['fbx'],{key})[key]
    back=io.read_surface(check,100,io.ORIGINS[key])
    n=len(kept)
    actual=np.array(back.faces[:n])
    ix=np.linalg.norm(kept[:,:,None,:3]-actual[:,None,:,:3],axis=3).argmin(2)
    err=np.abs(kept-np.take_along_axis(actual,ix[:,:,None],axis=1)).max((0,1))
    assert err[:3].max()<.002 and err[6:].max()<1e-5 and err[3:6].max()<.003
    assert np.array_equal(back.slots[:n],mesh.slots[:n]) and check['slots']==raw['slots']
    points=np.array(new.faces)[:,:,:3]
    updated['orientationWitnessesLocalCm']=(points[[8,cap_first+7,-4],0]-io.ORIGINS[key]).tolist()
    fit=dict(kept=n,removed=len(keep)-n,added=len(new.faces),capStart=n+cap_first,
             keptMaximumErrorCm=float(err[:3].max()),centre=centre.tolist(),source=row['sha256'])
    (out/'manifest.json').write_text(json.dumps({'parts':{key:updated}},indent=2))
    (out/'fit.json').write_text(json.dumps(fit,indent=2))
    print(fit)


if __name__=='__main__':
    main()
