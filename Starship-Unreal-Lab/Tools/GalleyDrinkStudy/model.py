"""Build the B galley drink station in K-01 ship centimetres. Run with Blender in background."""
import importlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01GalleyDrinkStudy/cradles-b"
sys.path.insert(0, str(LAB / "Tools/PilotSeat756"))
from sections import mesh_object, ring_rect, rod, solid
sys.path.insert(0, str(Path(bpy.utils.resource_path("LOCAL")) / "scripts/addons_core/io_scene_fbx"))
import fbx2json

MIRROR = np.array((1., -1., 1.))
TEAL, STEEL = "mat_0000", "mat_0002"
KETTLE = np.array((-111., -266.))
CUP_SHIFT = np.array((20., -12., 0.))
CUP = np.array((-94., -233.)) + CUP_SHIFT[:2]
manifest = json.loads((LAB / "SourceData/import-manifest.json").read_bytes())
rows = {r["id"]: r for r in manifest["parts"]}
actors = {r["actor"]: r for r in json.loads((LAB / "SourceData/runtime-bindings.json").read_bytes())["actors"]}
batches = {}
assets = {}
exports = []


def key(n):
    return f"part_{n:05d}"


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def layer_array(node, name):
    return next(child for child in node.elems if child.id == name).props[0]


def source(n, shift=(0, 0, 0)):
    """Reconstruct source corner order, both UV sets and split normals for the translated cup."""
    row = rows[key(n)]
    fn = row["fbx"]
    if fn not in batches:
        importlib.reload(fbx2json)
        root, _ = fbx2json.parse(str(LAB / "SourceData/FBX" / fn), use_namedtuple=True)
        objects = next(e for e in root.elems if e.id == b"Objects")
        batches[fn] = {e.props[1].split(b"\0")[0].decode(): e for e in objects.elems if e.id == b"Geometry"}
    g = batches[fn][key(n)]
    raw = np.asarray(layer_array(g, b"Vertices")).reshape(-1, 3)
    xyz = raw * 100 + (np.asarray(row["origin"]) + shift) * MIRROR
    indices = np.asarray(layer_array(g, b"PolygonVertexIndex"))
    corner = np.where(indices < 0, -1 - indices, indices)
    ends = np.flatnonzero(indices < 0)
    faces = [tuple(corner[a:b+1]) for a, b in zip([0, *(ends[:-1]+1)], ends)]
    mesh = bpy.data.meshes.new(key(n))
    mesh.from_pydata(xyz.tolist(), [], faces)
    mesh.update()
    mesh.materials.append(mat(row["slots"][0]))
    for i, layer in enumerate(e for e in g.elems if e.id == b"LayerElementUV"):
        uv = np.asarray(layer_array(layer, b"UV")).reshape(-1, 2)
        assert layer_array(layer, b"MappingInformationType") == b"ByPolygonVertex"
        uv = uv[np.asarray(layer_array(layer, b"UVIndex"))]
        channel = mesh.uv_layers.new(name=("UVMap", "SurfaceUV")[i])
        channel.data.foreach_set("uv", uv.astype("f").ravel())
    mesh.uv_layers.active_index = 0
    normal = next(e for e in g.elems if e.id == b"LayerElementNormal")
    normals = np.asarray(layer_array(normal, b"Normals")).reshape(-1, 3)[np.asarray(layer_array(normal, b"NormalsIndex"))]
    assert all(p.loop_total == 3 for p in mesh.polygons) and len(normals) == len(mesh.loops)
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.normals_split_custom_set(normals.tolist())
    ob = bpy.data.objects.new(key(n), mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def flat_ring(name, rings, material, smooth=False):
    """Closed cross-section swept around a closed XY perimeter."""
    n = len(rings[0])
    faces = [(j*n+i, j*n+(i+1)%n, ((j+1)%len(rings))*n+(i+1)%n, ((j+1)%len(rings))*n+i)
             for j in range(len(rings)) for i in range(n)]
    return solid(name, np.asarray(rings).reshape(-1, 3) * MIRROR, faces, material, smooth)


def rect(cx, cy, w, d, radius, z):
    return [(x, y, z) for x, y in ring_rect(cx, cy, w/2, d/2, radius, 5)]


def convex_hull(points):
    points = sorted(set((round(float(x), 5), round(float(y), 5)) for x, y in points))
    def turn(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    def chain(vertices):
        result = []
        for p in vertices:
            while len(result) >= 2 and turn(result[-2], result[-1], p) <= 1e-8:
                result.pop()
            result.append(p)
        return result
    return np.array(chain(points)[:-1] + chain(reversed(points))[:-1])


def kettle_radius(body):
    pts = np.array([tuple(v.co) for v in body.data.vertices]) * MIRROR
    # The broadest station is at 118 cm. Fitting a circle to the AABB clips the four rounded corners.
    hull = convex_hull(pts[np.isclose(pts[:, 2], 118., atol=.02), :2] - KETTLE)
    edges = np.roll(hull, -1, axis=0) - hull
    def radius(a):
        d = np.array((math.cos(a), math.sin(a)))
        cross = d[0]*edges[:,1] - d[1]*edges[:,0]
        radii = (hull[:,0]*edges[:,1]-hull[:,1]*edges[:,0]) / np.where(abs(cross)>1e-10,cross,np.inf)
        return min(radii[cross > 1e-8])
    return radius


def grip(label, center, radius, angles, bottom, top, inner_gap, thickness, count):
    """Low side cheeks taper towards the hand opening. The metal foot follows the same perimeter."""
    outline, foot = [], []
    for i, a in enumerate(np.radians(np.linspace(*angles, count))):
        t = min(i, count-1-i) / (count-1)
        k = min(t/.145, 1.)
        h = bottom + 1.4 + (top-bottom-1.4)*k*k*(3-2*k)
        inner = radius(a) + inner_gap
        def section(profile):
            return [(center[0]+(inner+r)*math.cos(a), center[1]+(inner+r)*math.sin(a), z) for r,z in profile]
        outline.append(section([(0,bottom+.20),(0,h-.35),(.18,h-.09),(.40,h),(thickness-.32,h),
                                (thickness-.06,h-.14),(thickness,h-.41),(thickness+.25,bottom+.22),
                                (thickness+.12,bottom),(0.25,bottom)]))
        foot.append(section([(-.11,bottom-.62),(-.11,bottom+.03),(.05,bottom+.12),
                             (thickness+.31,bottom+.12),(thickness+.49,bottom-.05),
                             (thickness+.49,bottom-.48),(thickness+.30,bottom-.62)]))
    return [mesh_object(label,outline,mat(TEAL),True),mesh_object(label+" folded foot",foot,mat(STEEL),True)]


def grid_plate():
    """Joined sheet with through-perforations, an underside and cut edges; only its perimeter has returns."""
    nx, ny = 5, 5
    w, d = 20., 24.
    cx, cy = CUP + (0, 1.8)
    verts, faces, cache = [], [], {}
    segments = 8
    angles = np.pi/4 + np.arange(segments)*math.tau/segments
    def idx(p):
        p = tuple(round(float(v), 6) for v in p)
        if p not in cache:
            cache[p] = len(verts)
            verts.append(p)
        return cache[p]
    for i in range(nx):
        for j in range(ny):
            x, y = cx-w/2+(i+.5)*w/nx, cy-d/2+(j+.5)*d/ny
            rings = []
            for outside,z,hx,hy in ((True,113,w/nx/2,d/ny/2),(False,113,.55,1.22),
                                    (False,112.83,.43,1.10),(False,112.47,.43,1.10),
                                    (True,112.47,w/nx/2,d/ny/2)):
                ring = []
                for a in angles:
                    u, v = math.cos(a), math.sin(a)
                    f = max(abs(u),abs(v)) if outside else 1.
                    ring.append(idx((x+hx*u/f, y+hy*v/f,z)))
                rings.append(ring)
            for a,b in zip(rings,rings[1:]):
                faces.extend((a[k],a[(k+1)%segments],b[(k+1)%segments],b[k]) for k in range(segments))
            for k in range(segments):
                a,b = rings[0][k],rings[0][(k+1)%segments]
                if any(abs(verts[a][axis]-edge)<2e-6 and abs(verts[b][axis]-edge)<2e-6
                       for axis,edge in ((0,cx-w/2),(0,cx+w/2),(1,cy-d/2),(1,cy+d/2))):
                    faces.append((a,b,rings[-1][(k+1)%segments],rings[-1][k]))
    return solid("Lift-out perforated drip plate",np.array(verts)*MIRROR,faces,mat(STEEL))


def combine(pieces, first_slot):
    active = next(o for o in pieces if o.data.materials[0].name == first_slot)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in pieces:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.join()
    return active


def register(n, obj):
    part = key(n)
    row = rows[part]
    assert not actors[part]["collisionEnabled"] and not actors[part]["mechanism"]
    obj.name = obj.data.name = part
    obj.data.calc_loop_triangles()
    slots = [m.name for m in obj.data.materials]
    assert slots[0] == row["slots"][0] and len(slots)==len(set(slots))
    assert len(obj.data.uv_layers) == 2 and min(t.area for t in obj.data.loop_triangles)>1e-7
    xyz = np.array([tuple(v.co) for v in obj.data.vertices])*MIRROR - row["origin"]
    asset = "/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+part
    assets[part] = dict(asset=asset,sourceTriangles=row["triangles"],triangles=len(obj.data.loop_triangles),
                        slots=slots,uvChannels=2,pivot=row["origin"],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    exports.append((obj,assets[part]))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
(OUT / "fbx").mkdir(exist_ok=True,parents=True)
kettle = source(179)
source(1343)
source(1344)
for n in (1345,1346,1347):
    register(n, source(n,CUP_SHIFT))

parts = grip("Kettle wrap",KETTLE,kettle_radius(kettle),(131,409),111.7,120.5,.48,1.31,42)
for label,angles in (("Cup right",(-59,48)),("Cup left",(132,239))):
    parts += grip(label,CUP,lambda a:7.5,angles,113.50,120.75,.36,1.02,17)
cx,cy = -94.8,-254.5
station = [rect(cx,cy,w,d,r,z) for w,d,r,z in
           ((74,56.6,4.5,108.03),(74.6,57.2,4.8,108.20),(74.6,57.2,4.8,109.32),
            (74.2,56.8,4.6,109.56),(73.25,55.85,4.2,109.56),(72.5,55.1,3.9,108.75))]
parts.append(mesh_object("Rolled spill tray",station,mat(STEEL)))
parts.append(rod("Kettle seat",[(KETTLE[0],KETTLE[1],z) for z in (108.76,109.2,111.37,111.69,112.85,113.)],
                 (13.6,14.05,14.05,13.8,11.,10.8),mat(TEAL),32))
# The keeper feet sit on a narrow matching plinth, including the square-ish kettle corners.
shape = kettle_radius(kettle)
plinth = []
for delta,z in ((1.97,108.75),(2.35,108.98),(2.35,110.82),(2.05,111.13)):
    plinth.append([(KETTLE[0]+(shape(a)+delta)*math.cos(a),KETTLE[1]+(shape(a)+delta)*math.sin(a),z)
                   for a in np.linspace(0,math.tau,44,endpoint=False)])
parts.append(mesh_object("Kettle keeper pedestal",plinth,mat(STEEL)))
gcx,gcy = CUP + (0, 1.8)
def grid_edge(w,d,z):
    # Square inner opening mates the straight-sided grate, with a small removal clearance.
    return rect(gcx,gcy,w,d,.13,z)
pan = [rect(gcx,gcy,*p) for p in ((23.2,27.2,1.6,108.76),(23.8,27.8,1.9,109.02),
                                  (23.8,27.8,1.9,112.35),(23.45,27.45,1.75,112.82))]
pan += [grid_edge(20.25,24.25,112.82),grid_edge(20.25,24.25,109.42),
        grid_edge(19.75,23.75,109.04),rect(gcx,gcy,22.6,26.6,1.4,109.04)]
parts.append(flat_ring("Pressed drain well",pan,mat(STEEL)))
parts.append(mesh_object("Drain well liner",[rect(gcx,gcy,20.24,24.24,.16,108.78),
                                            rect(gcx,gcy,20.24,24.24,.16,109.17)],mat(TEAL)))
parts.append(grid_plate())
register(178,combine(parts,TEAL))

# A dedicated low drinking-water spout behind the cup. The existing wash tap stays on the right.
bx,by = CUP + (8.5,-19.2)
nozzle = []
def sleeve(label,x,y,heights,radii,finish=STEEL):
    return rod(label,[(x,y,z) for z in heights],radii,mat(finish),18)
nozzle.append(sleeve("Foot flange",bx,by,[108.78,109.05,109.8,110.12],[3.5,3.72,3.72,3.30]))
nozzle.append(sleeve("Foot seal",bx,by,[110.11,110.48],[2.56,2.47],TEAL))
direction = (CUP - (bx,by)) / np.linalg.norm(CUP - (bx,by))
rear = np.array((bx,by))
def at(dist,z):
    return (*tuple(rear+direction*dist),z)
elbow_z, bend = 144.0, 3.7
path = [at(0,110.45),at(0,elbow_z)]
for t in np.linspace(0,math.pi/2,7)[1:]:
    path.append(at(bend*(1-math.cos(t)),elbow_z+bend*math.sin(t)))
run = np.linalg.norm(CUP - rear)
path += [at(run-2.25,elbow_z+bend)]
for t in np.linspace(0,math.pi/2,7)[1:]:
    path.append(at(run-2.25+2.25*math.sin(t),elbow_z+bend-2.25*(1-math.cos(t))))
path.append(at(run,elbow_z+.38))
nozzle.append(rod("Single bent filling spout",path,[1.32]*len(path),mat(STEEL),18))
# Hollow collar and recessed dark outlet; the outlet ends above the cup on its centre line.
tip = []
for r,dz in ((1.30,.52),(1.54,.34),(1.54,-.85),(1.40,-1.11),
             (.98,-1.11),(.89,-.95),(.89,.28),(1.25,.52)):
    z = elbow_z+dz
    tip.append([(CUP[0]+r*math.cos(a),CUP[1]+r*math.sin(a),z) for a in np.linspace(0,math.tau,22,endpoint=False)])
nozzle.append(flat_ring("Rolled outlet lip",tip,mat(STEEL),True))
nozzle.append(sleeve("Outlet insert",*CUP,[elbow_z+.06,elbow_z+.25],[.90,.90],TEAL))
register(1348,combine(nozzle,STEEL))
facts = dict(cupShiftCm=CUP_SHIFT.tolist(), cupCentreCm=CUP.tolist(), kettleCentreCm=KETTLE.tolist(),
             kettleGripFrontOpeningDeg=82, cupGripFrontOpeningDeg=84, cupGripSideWallCm=1.02,
             outletToCupRimCm=round(elbow_z-1.11-133.,2), drainThroughHoles=25, washTap=key(1332))
# There is enough vertical travel to lift the loaded cup past both side cheeks and then draw it forward.
facts["cupLiftToClearCm"] = 8.2
facts["clearanceAtTopOfLiftCm"] = round(elbow_z-1.11-(133.8+facts["cupLiftToClearCm"]),2)
assert 113+facts["cupLiftToClearCm"] > 120.75 and facts["clearanceAtTopOfLiftCm"]>.6
(OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,details=facts),indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Drink-B.blend"))
for obj,spec in exports:
    pivot = np.array(spec["pivot"])*MIRROR
    for v in obj.data.vertices:
        v.co = (np.array(v.co)-pivot)/100
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(spec["asset"]).name+".fbx")),use_selection=True,
                             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
print("Drink station exported", {n:r["triangles"] for n,r in assets.items()}, flush=True)
