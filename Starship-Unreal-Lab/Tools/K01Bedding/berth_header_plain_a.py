"""Form two flush access leaves and a shelf-end projector for the isolated berth wall."""
from pathlib import Path
import json
import sys
from math import atan2, cos, pi, sin

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import berth_books as books
import berth_fold_a as fold
import berth_round_lamp_wall_seat as fb
import sliding_fronts as geo

OUT = geo.STUDY / "berth-header-plain-a"
BASE = geo.STUDY / "berth-shelf-fold-a/fixture-correction"
LENS = np.array([300., -267.2, 169.8])
AXIS = (fold.TARGET-LENS)/np.linalg.norm(fold.TARGET-LENS)
PAINT, METAL, SHADOW = "mat_0234", "mat_0002", "mat_0000"
FRONT = -308.29
RETIRED = ["part_00005", "part_00008", "part_01410", "part_02639",
           "part_02640", "part_02647", "part_02648", "text_part_02642"]


def wall(ident):
    row = json.loads((BASE/"geometry.json").read_bytes())["assets"][ident]
    path = BASE/"fbx"/(Path(row["asset"]).name + ".fbx")
    assert geo.digest(path) == row["sha256"]
    tree, version = fb.decode(path)
    g = fb.geometry(tree)
    raw = np.array(fb.prop(g,b"Vertices")).reshape(-1,3)
    ship = raw * (100 * geo.MIRROR) + row["pivot"]
    old = ship.copy()
    paint = ship[:,2] > 195.79
    # The formed panel is carried by this backing. Recess its former face behind the catch sockets.
    ship[paint,1] -= 1.75
    rolled = (~paint) & (ship[:,2] > 192.70) & (ship[:,1] > -308.72)
    ship[rolled,1] = -308.72 + .022*(ship[rolled,1]+308.72)
    assert np.max(ship[rolled,1]) < -308.66 and np.count_nonzero(rolled)>8
    positions = (ship - row["pivot"]) / (100*geo.MIRROR)
    changed = paint | rolled
    positions[~changed] = raw[~changed]
    fb.replace(g,b"Vertices",positions.ravel())
    polys = np.array(fb.prop(g,b"PolygonVertexIndex"))
    vertex = np.where(polys < 0,-polys-1,polys)
    faces = fb.split(polys)
    normals = fb.one(g.elems,b"LayerElementNormal")
    values = np.array(fb.prop(normals,b"Normals")).reshape(-1,3).tolist()
    index = np.array(fb.prop(normals,b"NormalsIndex"))
    for loops in faces:
        selected = vertex[loops]
        if not rolled[selected].any():
            continue
        pts = positions[selected]
        n = np.sum(np.cross(pts, np.roll(pts,-1,axis=0)),axis=0)
        length = np.linalg.norm(n)
        if length > 1.e-10:
            n /= length
            if np.dot(n,values[index[loops[0]]]) < 0:
                n *= -1
            index[loops] = len(values)
            values.append(n.tolist())
    fb.replace(normals,b"Normals",np.array(values).ravel())
    fb.replace(normals,b"NormalsIndex",index)
    dst = OUT/"fbx"/path.name
    fb.encode_bin.write(str(dst),fb.encode(tree),version)
    result = fb.geometry(fb.decode(dst)[0])
    assert result == g
    assert np.array_equal(old[~changed],ship[~changed])
    delta = ship - row["pivot"]
    record = {k:row[k] for k in ("asset","pivot","sourceTriangles","triangles","slots","sourceSlots","uvChannels")}
    record.update(bounds=[delta.min(0).tolist(),delta.max(0).tolist()],sha256=geo.digest(dst),inputSha256=row["sha256"],
                  rolledEdgeVerticesFlattened=int(rolled.sum()),lowerUnchangedVertices=int((~changed).sum()))
    return record


def access_leaf(left):
    part = geo.Part("part_00004" if left else "part_00009")
    low, high = 195.83, 225.65
    # A small offset in the joint returns to the original module centre at its top.
    seam = [(239.99,low),(239.99,201.40),(240.31,201.84),
            (241.76,202.27),(242.07,202.69),(242.07,high)]
    gap = .22
    edge = [(x + (-gap/2 if left else gap/2),z) for x,z in seam]
    outer = 80.16 if left else 388.12
    c = (94.7 if left else 372.8,211.8)
    # The plainer sections meet a small rectangular front patch pierced for the quarter-turn catch.
    patch = 3.0
    j = c[0]+patch if left else c[0]-patch
    k = c[0]-patch if left else c[0]+patch
    outerpath = [(outer,low),(outer,high)]
    p = sorted({low,c[1]-patch,c[1]+patch,high,*[z for _,z in edge]})
    def boundary(z,points):
        return float(np.interp(z,[v[1] for v in points],[v[0] for v in points]))
    def point(x,z):
        return (x,FRONT,z)
    def plate_quad(a,b,z0,z1):
        part.face(part.loop([point(boundary(z0,a),z0),point(boundary(z0,b),z0),
                             point(boundary(z1,b),z1),point(boundary(z1,a),z1)]),PAINT)
    jpath = [(j,low),(j,high)]
    kpath = [(k,low),(k,high)]
    for z0,z1 in zip(p,p[1:]):
        plate_quad(outerpath,kpath,z0,z1)
        plate_quad(jpath,edge,z0,z1)
        if z0 < c[1]-patch-.001 or z1 > c[1]+patch+.001:
            plate_quad(kpath,jpath,z0,z1)
    # Fold the visible perimeter behind the well and bevel its marginal 0.07 cm.
    boundary_xz = [*outerpath,*reversed(edge)]
    profile = []
    for y,dx,dz in [(FRONT,0.,0.),(FRONT-.07,.035,.035),(FRONT-.62,.035,.035),
                      (FRONT-.74,-.09,-.09)]:
        profile.append([(x+np.sign(x-(outer+edge[0][0])/2)*dx,y,
                         z+np.sign(z-(low+high)/2)*dz) for x,z in boundary_xz])
    part.loft(profile,PAINT,False,False)
    # Fill the square perimeter down to a circular throat, with a recessed flush slotted head.
    directions = [a*pi/16 for a in range(32)]
    def ring(radius,y,square=False):
        return [(c[0]+cos(a)*radius/(max(abs(cos(a)),abs(sin(a))) if square else 1.),y,
                 c[1]+sin(a)*radius/(max(abs(cos(a)),abs(sin(a))) if square else 1.)) for a in directions]
    section = [ring(patch,FRONT,True),ring(1.04,FRONT),ring(.95,FRONT-.05),
               ring(.76,FRONT-.39),ring(.66,FRONT-.43)]
    part.loft(section,PAINT,False,False,[PAINT,PAINT,METAL,SHADOW])
    part.face(part.loop(ring(.67,FRONT-.45)),SHADOW)
    # Genuine recessed tool groove. Each crescent owns its cap and two square slot walls.
    for side in (-1,1):
        angles = np.linspace(.17,pi-.17,17) + (0 if side==1 else pi)
        outline = [(c[0]+.625*cos(a),c[1]+.625*sin(a)) for a in angles]
        part.loft([[(x,FRONT+d,z) for x,z in outline] for d in (-.43,-.295,-.27)],
                  METAL,False,True)
    obj = part.object()
    # The separate coplanar front quads and their open socket annulus have no enclosed
    # volume for Blender's generic orientation pass. Point every exposed front into the room.
    for poly in obj.data.polygons:
        yy = [obj.data.vertices[v].co.y for v in poly.vertices]
        if max(yy)-min(yy) < .0001 and min(yy) < -FRONT+.46 and poly.normal.y > 0:
            poly.flip()
    obj.data.update()
    assert all(poly.normal.y < -.99 for poly in obj.data.polygons
               if all(abs(obj.data.vertices[v].co.y+FRONT)<.0001 for v in poly.vertices))
    return obj


def short_shelf():
    # Use the accepted shelf sections and material zoning through the entire curved portion.
    obj = fold.make_shelf()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        x = v.co.x
        v.co.z += 1.28*fold.ease((x-282.5)/5.)
    result = bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                    dist=.0001,plane_co=(309.2,0,0),plane_no=(1,0,0),clear_outer=True)
    edges = [e for e in result["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    caps = bmesh.ops.holes_fill(bm,edges=edges)["faces"]
    assert len(caps)==1
    caps[0].material_index=obj.data.materials.find(fold.SHELF)
    for layer in bm.loops.layers.uv.values():
        for loop in caps[0].loops:
            loop[layer].uv=(loop.vert.co.y/100,loop.vert.co.z/100)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def optic_stand():
    part = geo.Part("part_02638")
    metal = "mat_0247"
    # A folded bookend grows out of the rear of the shelf and tapers forward into the optical socket.
    # Its top at the emitter lies strictly behind the exit plane perpendicular to the optical axis.
    yz = [(-291.3,162.91),(-291.3,171.85),(-290.6,172.34),(-287.8,172.34),
          (-283.2,168.04),(-280.7,166.90),(-271.4,166.40),(-266.75,165.27),(-266.75,162.91)]
    part.loft([[(x,y,z) for y,z in yz] for x in (299.60,300.25)],metal,False,True)
    flange=[(298.70,-292),(303.9,-292),(305.4,-290.4),(305.4,-269.4),(303.9,-265.95),
            (299.03,-265.95),(298.70,-267.38)]
    part.loft([[(x,y,z) for x,y in flange] for z in (162.96,163.34)],metal,False,True)
    # An enclosed pivot foot intersects the rear of the collar, while its whole optical front stays clear.
    def ray_profiles(depths):
        across=np.cross(AXIS,[1.,0.,0.]);across/=np.linalg.norm(across)
        other=np.cross(AXIS,across)
        return [[tuple(LENS+t*AXIS+r*(across*cos(a)+other*sin(a))) for a in np.arange(24)*pi/12]
                for t,r in depths]
    heel=LENS-2.70*AXIS
    stem=ray_profiles([(-2.70,1.68)]) [0]
    foot=[(x+.32,y-.82,163.15) for x,y,z in stem]
    part.loft([foot,stem],metal,False,True)
    books.optical_ring(part,LENS,AXIS,[(-2.83,1.70),(-2.60,1.90),(-.25,1.82),(-.04,1.63),
                        (-.04,1.34),(-.25,1.28)],[metal,metal,metal,SHADOW,SHADOW])
    books.optical_ring(part,LENS,AXIS,[(-.24,1.26),(-.07,1.26),(0.,1.10)],["mat_0256","mat_0256"])
    return part.object()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"fbx").mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    walls = {name:wall(name) for name in ("part_02374","part_02371")}
    objects = [access_leaf(True),access_leaf(False),short_shelf(),optic_stand()]
    for obj in objects:
        used = {p.material_index for p in obj.data.polygons}
        for i in reversed(range(len(obj.data.materials))):
            if i not in used:
                obj.data.materials.pop(index=i)
    blend=OUT/"K01-Berth-Plain-A.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    geo.OUT=OUT
    assets=geo.export(objects)
    for row in assets.values():
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    assets.update(walls)
    report=dict(assets=assets,retiredIds=RETIRED,newLensCm=LENS.tolist(),lensAxis=AXIS.tolist(),
                ceilingTargetCm=fold.TARGET.tolist(),frontYcm=FRONT,jointWidthCm=.22,
                shelfHeightCm=163.,shelfRightEndCm=309.2,bookGuardRetained="part_01311",
                blindSigns=["SIGN_HabitatHeader","SIGN_Access_24"],blendSha256=geo.digest(blend),
                testOnly=True,desktopInstalled=False,addCollision=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("Plain access leaves, formed shelf, fixed optic:",[(k,v["triangles"]) for k,v in assets.items()])


if __name__ == "__main__":
    main()
