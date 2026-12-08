"""Blender background. Build the tied K-01 berth curtain in ship centimetres."""
from pathlib import Path
import json
import math
import sys

import bpy
import numpy as np


LAB = Path(__file__).resolve().parents[2]
FITTED = "--" in sys.argv and sys.argv[sys.argv.index("--")+1:] == ["fit"]
STUDY = LAB / "Automation/Evidence/K01BunkCurtainStudy/strap-a"
OUT = STUDY/"fit" if FITTED else STUDY
FBX = OUT / "fbx"
FBX.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
tau = math.tau
sin, cos = math.sin, math.cos
cloth_id, belt_id = "part_00160", "part_00161"
source_rows = json.loads((LAB / "SourceData/import-manifest.json").read_bytes())
if isinstance(source_rows, dict):
    source_rows = source_rows["parts"]
rows = {r["id"]: r for r in source_rows}
colors = {"mat_0023": (.455,.486,.463), "mat_0012": (.573,.416,.224), "mat_0000": (.094,.141,.157)}
if FITTED:
    colors["mat_0008"]=(.510,.451,.310)
materials = {}
for name, color in colors.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    materials[name] = mat


class Piece:
    def __init__(self, name, slot_names):
        self.name = name
        self.slots = slot_names
        self.points, self.faces, self.indices, self.uvs, self.smooth = [], [], [], [], []

    def point(self, xyz, uv=(0, 0)):
        self.points.append(tuple(float(k) for k in xyz))
        self.uvs.append(tuple(uv))
        return len(self.points)-1

    def face(self, verts, slot=0, smooth=True):
        self.faces.append(tuple(verts))
        self.indices.append(slot)
        self.smooth.append(smooth)

    def grid(self, points, uvs, slot=0, wrap=False):
        ids = [[self.point(p, uv) for p, uv in zip(row, uvrow)] for row, uvrow in zip(points, uvs)]
        width = len(ids[0])
        for r in range(len(ids)-1):
            for c in range(width if wrap else width-1):
                n = (c+1) % width
                self.face((ids[r][c], ids[r][n], ids[r+1][n], ids[r+1][c]), slot)
        return ids

    def object(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x,-y,z) for x,y,z in self.points], [], self.faces)
        mesh.update()
        for slot in self.slots:
            mesh.materials.append(materials[slot])
        mesh.uv_layers.new(name="UVMap")
        fabric_uv = mesh.uv_layers.new(name="SourceProjection") if FITTED else None
        uv = mesh.uv_layers["UVMap"]
        for p in mesh.polygons:
            p.use_smooth = self.smooth[p.index]
            p.material_index = self.indices[p.index]
            for li in p.loop_indices:
                u,v = self.uvs[mesh.loops[li].vertex_index]
                uv.data[li].uv = (u,v)
                if fabric_uv:
                    # M_Industrial samples Fabric on channel 1. The stock
                    # blanket uses one UV unit per metre of fabric.
                    fabric_uv.data[li].uv = (u*.93,v*.62) if self.name==cloth_id else (u*.24,v*.08)
        mesh.uv_layers.active_index=0
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        return obj


# The profile is cut on a slight bias. The two rows under the web follow its
# outside profile. Surplus cloth goes into the folds on either side of the tie.
Z = (64., 77., 97., 109., 114., 119.8, 125., 145., 171., 199., 217., 229.)
profiles = (
    (318.0,318.4,319.0,319.7,319.8,319.8,319.7,318.9,318.0,317.65,317.9,318.),
    (18.8,18.1,14.5,10.7,8.85,8.85,10.1,15.0,19.7,22.4,23.8,24.2),
    (-177.5,-177.4,-177.5,-177.4,-177.25,-177.25,-177.5,-177.7,-178.1,-178.1,-177.8,-175.4),
    ((2.8 if FITTED else 4.0),(3.45 if FITTED else 4.4),4.45,4.65,4.60,4.60,4.65,4.4,4.15,3.8,3.0,2.1),
)


def interp(z, values):
    i = max(0, min(len(Z)-2, next((i for i in range(len(Z)-1) if z <= Z[i+1]), len(Z)-2)))
    h = Z[i+1]-Z[i]
    u = max(0., min(1., (z-Z[i])/h))
    def slope(k):
        if k == 0:
            return (values[1]-values[0])/(Z[1]-Z[0])
        if k == len(Z)-1:
            return (values[-1]-values[-2])/(Z[-1]-Z[-2])
        l = (values[k]-values[k-1])/(Z[k]-Z[k-1])
        r = (values[k+1]-values[k])/(Z[k+1]-Z[k])
        return 2*l*r/(l+r) if l*r > 0 else 0.
    return (2*u**3-3*u*u+1)*values[i] + (u**3-2*u*u+u)*h*slope(i) + (-2*u**3+3*u*u)*values[i+1] + (u**3-u*u)*h*slope(i+1)


def smoothstep(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


def surface(q, z):
    # q in [-1,1], from the aft selvedge to the forward one.
    cx, half, cy, depth = [interp(z,p) for p in profiles]
    u = (q+1)*.5
    x = cx+q*half
    pin = smoothstep((z-192.)/37.)
    waist = math.exp(-((z-117.)/13.)**2)
    belly = sin((z-64.)/165.*math.pi)
    phase = (2.82*u + .13*sin(tau*(u-.13)) +
             .20*sin((z-101.)/35.+3.4*u) + .18*belly*(u-.22))
    wave = .86*cos(tau*phase)+.14*cos(2*tau*phase+.62)
    envelope = (1-waist)*(.72+.28*max(0.,1-q*q)) + waist*math.sqrt(max(0., 1-q*q))
    y = cy + depth*envelope*wave
    y += (1-waist)*(.49*sin(9*u-(z-70.)/24.)+.28*q)
    y = y*(1-pin) + pin*(-175.45+2.02*cos(tau*(x-298.)/10.))
    hem = (1-smoothstep((z-64.)/10.))*(1.5*q + .95*sin(tau*(1.4*u+.08))+.48*cos(5*math.pi*u))
    scallop = pin*(-.9+1.1*cos(tau*(x-298.)/10.))
    lift = smoothstep((114.-z)/50.) if FITTED else 0.
    return np.array((x, y+4.25*lift, z+hem+scallop+13.75*lift))


cloth = Piece(cloth_id, ["mat_0023"])
cloth_z = sorted(set(list(np.linspace(64,229,31)) + list(Z) + [65.3, 67.2, 226.6]))
qs = sorted(set(list(np.linspace(-1,1,55)) + [-.985,-.960,.960,.985]))
pts, uv = [], []
for z in cloth_z:
    row, tex = [], []
    for q in qs:
        p = surface(q,z)
        # Densely folded perimeter and the stitched bottom turn catch a softer
        # highlight than the field. Neither is a dark line painted on the mesh.
        p[1] += .18*math.exp(-((z-65.3)/.65)**2) + .13*math.exp(-((abs(q)-.985)/.009)**2)
        row.append(p)
        tex.append(((q+1)*.365, (z-64.)/62.))
    pts.append(row)
    uv.append(tex)
sheet = cloth.grid(pts,uv)
# Sewn returns lie behind each edge and turn the hem back on itself.
for edge, sign in [(0,1),(-1,-1)]:
    for a,b in zip(range(len(cloth_z)-1), range(1,len(cloth_z))):
        if a==0:
            old = cloth.point(pts[a][edge]+np.array((.29*sign,-.31,.03)),uv[a][edge])
        new = cloth.point(pts[b][edge]+np.array((.29*sign,-.31,.03)),uv[b][edge])
        cloth.face((sheet[a][edge],sheet[b][edge],new,old))
        old = new
for j in range(len(qs)-1):
    if j==0:
        left = cloth.point(pts[0][j]+np.array((0,-.35,.88)),uv[0][j])
    right = cloth.point(pts[0][j+1]+np.array((0,-.35,.88)),uv[0][j+1])
    cloth.face((sheet[0][j],left,right,sheet[0][j+1]))
    left = right

# Each tape wraps over the lower wire of its own existing ring. Both ends
# disappear into the reinforced header. The five rings stay on the original rod.
ring_rows = [rows[f"part_{n:05d}"] for n in range(1317,1322)]
rings = sorted([(np.asarray(r["boundsMin"])+np.asarray(r["boundsMax"]))/2 for r in ring_rows],key=lambda p:p[0])
for rx,ry,rz in rings:
    course = [(-1.46,-.82,-10.6),(-1.27,-.03,-6.5),(-1.02,.0,-4.55),
              (-.87,.0,-3.70),(-.44,.0,-3.31),(.37,.0,-3.30),
              (.85,.0,-3.64),(1.04,.0,-4.26),(1.24,-.10,-6.60),(1.50,-.82,-10.6)]
    rr=[]; tt=[]
    for k,(x,y,z) in enumerate(course):
        rr.append([(rx+x,ry+y+w,rz+z) for w in (-.79,.79)])
        tt.append([(0,k/len(course)),(.04,k/len(course))])
    cloth.grid(rr,tt)

belt = Piece(belt_id, ["mat_0012","mat_0000","mat_0008"] if FITTED else ["mat_0012","mat_0000"])
cx, cy, rx, ry = 319.8, -177.25, 9.08, 4.87


def web(a, z, pad=0):
    return np.array((cx+(rx+pad)*cos(a),cy+(ry+pad)*sin(a),z+.33*cos(a+.35)))


angles = [tau*i/64 for i in range(64)]
cross = [(113.80,-.13),(113.66,.02),(113.82,.16),(114.18,.18),(119.64,.18),(119.94,.12),(120.01,-.04),(119.82,-.13)]
ribbon = []
for z,pad in cross:
    ribbon.append([belt.point(web(a,z,pad),(i/32,(z-113.66)/8.)) for i,a in enumerate(angles)])
for j in range(len(cross)):
    for i in range(64):
        a,b=i,(i+1)%64
        k=(j+1)%len(cross)
        belt.face((ribbon[j][a],ribbon[k][a],ribbon[k][b],ribbon[j][b]),2 if FITTED and 1<=j<=6 else 0)

# Dark webbing slider, including an open middle and the central crossbar.
# Coordinates for its frame are tangent to the belt at the aisle-facing quarter.
a = math.radians(132)
origin = web(a,116.84,.53)
tangent = np.array((-rx*sin(a),ry*cos(a),0)); tangent /= np.linalg.norm(tangent)
up = np.array((0.,0.,1.))
outward = np.cross(tangent,up); outward /= np.linalg.norm(outward)
def hardware(p,z,n=0.):
    return origin + p*tangent + z*up + n*outward


def rod(profile, closed=False):
    rings=[]
    for i,p in enumerate(profile):
        prior=profile[i-1] if i or closed else p
        nxt=profile[(i+1)%len(profile)] if i+1<len(profile) or closed else p
        direction=nxt-prior; direction/=np.linalg.norm(direction)
        axis=np.cross(outward,direction); axis/=np.linalg.norm(axis)
        ring=[belt.point(p+.36*(cos(k*tau/8)*outward+sin(k*tau/8)*axis),(i*.12,k/8)) for k in range(8)]
        rings.append(ring)
    for i in range(len(rings) if closed else len(rings)-1):
        j=(i+1)%len(rings)
        for k in range(8):
            l=(k+1)%8
            belt.face((rings[i][k],rings[i][l],rings[j][l],rings[j][k]),1)
    if not closed:
        belt.face(tuple(reversed(rings[0])),1,False)
        belt.face(rings[-1],1,False)


border=[]
for x,z,start in ((2.6,3.24,0),(-2.6,3.24,90),(-2.6,-3.24,180),(2.6,-3.24,270)):
    for i in range(5):
        r=math.radians(start+90*i/4)
        border.append(hardware(x+.57*cos(r),z+.57*sin(r)))
rod(border,True)
rod([hardware(.1,-3.58),hardware(.1,3.58)])
# Doubled-back tail laid over the web, downturned at the free end.
tail=[]; tail_uv=[]
for i,(da,drop,rise) in enumerate(((-.02,0,.38),(.10,0,.57),(.23,-.08,.6),(.48,-.18,.65),(.74,-.38,.6),(.96,-.97,.78),(1.05,-1.82,.98))):
    angle=a+da
    tail.append([web(angle,116.74+drop+k,rise) for k in (-2.20,2.20)])
    tail_uv.append([(i/6,0),(i/6,.55)])
belt.grid(tail,tail_uv,2 if FITTED else 0)

spec={}
objects=[]
for piece in (cloth,belt):
    obj=piece.object()
    objects.append(obj)
    obj.data.calc_loop_triangles()
    coords=np.asarray(piece.points)
    tris=np.asarray([tuple(f.vertices) for f in obj.data.loop_triangles],dtype=np.int32)
    idx=np.asarray([f.material_index for f in obj.data.loop_triangles],dtype=np.int16)
    row=rows[piece.name]
    asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+piece.name
    local=coords-np.array(row["origin"])
    spec[piece.name]=dict(asset=asset,triangles=len(tris),slots=piece.slots,sourceTriangles=row["triangles"],uvChannels=len(obj.data.uv_layers),
                          bounds=[local.min(0).tolist(),local.max(0).tolist()],pivot=row["origin"])
    np.savez_compressed(OUT/(piece.name+".npz"),pointsUE=coords,faces=tris,indices=idx,slots=np.array(piece.slots))

if FITTED:
    # The bedspread bulges towards the aisle under the original curtain.
    # Check the actual bed triangles, including points between the new hem's vertices.
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
    import fbx2json
    bed=rows["part_01296"]
    root,_=fbx2json.parse(str(LAB/"SourceData/FBX"/bed["fbx"]),use_namedtuple=True)
    geometry=next(g for n in root.elems if n.id==b"Objects" for g in n.elems
                  if g.id==b"Geometry" and g.props[1].split(b"\0")[0]==b"part_01296")
    arrays={n.id:n.props[0] for n in geometry.elems if n.id in (b"Vertices",b"PolygonVertexIndex")}
    bed_points=np.asarray(arrays[b"Vertices"]).reshape(-1,3)*(100,-100,100)+bed["origin"]
    bed_faces=[]; face=[]
    for k in arrays[b"PolygonVertexIndex"]:
        face.append(k if k>=0 else -k-1)
        if k<0:
            bed_faces.append(face);face=[]
    bed_tree=BVHTree.FromPolygons(bed_points.tolist(),bed_faces)
    def bedding_fit(file):
        data=np.load(file)
        points=data["pointsUE"]
        indices=data["faces"]
        tree=BVHTree.FromPolygons(points.tolist(),indices.tolist(),all_triangles=True)
        tris=points[indices]
        low=tris[tris[:,:,2].min(axis=1)<103]
        probes=np.vstack((points[points[:,2]<103],low.mean(axis=1),
                          (low[:,0]+low[:,1])*.5,(low[:,1]+low[:,2])*.5,(low[:,0]+low[:,2])*.5))
        heights=[]
        for x,y,z in probes:
            pos,_,_,_=bed_tree.ray_cast(Vector((x,y,115)),Vector((0,0,-1)),75)
            if pos is not None:
                heights.append(z-pos.z)
        return {"overlappingTrianglePairs":len(tree.overlap(bed_tree)),"verticalSamplesOverQuilt":len(heights),
                "leastSampledVerticalClearanceCm":round(float(min(heights)),3)}
    clearance={k:bedding_fit(p/(cloth_id+".npz")) for k,p in (("first",STUDY),("fitted",OUT))}
    (OUT/"bed-clearance.json").write_text(json.dumps(clearance,indent=2),encoding="utf8")
    assert clearance["fitted"]["overlappingTrianglePairs"]==0 and clearance["fitted"]["leastSampledVerticalClearanceCm"]>0,clearance

bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-BunkCurtain-A.blend"))
for obj in objects:
    ox,oy,oz=rows[obj.name]["origin"]
    for v in obj.data.vertices:
        x,y,z=v.co
        v.co=((x-ox)/100,(y+oy)/100,(z-oz)/100)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    dest=FBX/(Path(spec[obj.name]["asset"]).name+".fbx")
    bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={"MESH"},axis_forward="-Y",
                             axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
                             bake_space_transform=False,mesh_smooth_type="OFF",bake_anim=False)
report=dict(assets=spec,units="UE ship cm",anchorCentersUE=[p.round(4).tolist() for p in rings],
            curtainTopZ=229, waistCenterZ=117, unchangedRings=[r["id"] for r in ring_rows])
(OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print("Curtain and strap:", {part: data["triangles"] for part,data in spec.items()})
