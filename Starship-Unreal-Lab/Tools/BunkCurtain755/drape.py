"""Author the second tied-back curtain on the approved A assembly. Blender background."""
from pathlib import Path
import json
import math
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


LAB = Path(__file__).resolve().parents[2]
OLD = LAB / "Automation/Evidence/K01BunkCurtainStudy/strap-a/fit"
CENTERED = "--" in sys.argv and sys.argv[sys.argv.index("--")+1:]==["mid-tie"]
SOURCE = OLD.parent/"drape-r2" if CENTERED else OLD
OUT = OLD.parent / ("mid-tie" if CENTERED else "drape-r2")
FBX = OUT / "fbx"
FBX.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE / "K01-BunkCurtain-A.blend"))
bpy.context.preferences.filepaths.save_version = 0
spec = json.loads((SOURCE / "geometry.json").read_bytes())
stock = json.loads((LAB / "SourceData/import-manifest.json").read_bytes())["parts"]
rows = {r["id"]: r for r in stock}
rings = sorted(spec["anchorCentersUE"])
cloth = bpy.data.objects["part_00160"]
mat = cloth.data.materials[0]


def ease(t):
    t = max(0., min(t, 1.))
    return t*t*(3.-2.*t)


def spline(knots, t):
    """Interpolating open Catmull-Rom, parameterized by fixed material stations."""
    s = max(0., min(1., t))*(len(knots)-1)
    i = min(int(s), len(knots)-2)
    f = s-i
    a, b, c, d = (knots[max(0, min(len(knots)-1, j))] for j in (i-1,i,i+1,i+2))
    return .5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f*f*f)


# The cloth doubles back through the web. Distinct ridges can pass in front of
# one another around the tie without receiving a fake painted crease.
pressed = np.array([
    [-.97,-.02],[-.86,.38],[-.64,.69],[-.40,.78],[-.52,.19],
    [-.58,-.38],[-.39,-.77],[-.15,-.88],[-.22,-.10],[-.20,.51],
    [.01,.95],[.25,.85],[.14,.08],[.18,-.57],[.41,-.78],
    [.59,-.62],[.51,.02],[.58,.57],[.78,.49],[.96,.15],[.97,-.13]])
tau = math.tau
tie_z = 117.


def section(u, h):
    q = 2*u-1
    f = spline(pressed, u) * (8.83, 4.63)
    if h >= tie_z:
        # Nearly vertical borders in the upper half. A delayed sweep on the
        # right cuts obliquely across the lower body into the same fixed belt.
        rise = max(0., h-120.1)
        release = 1-math.exp(-(rise/(25.5-7*q))**1.45)
        fall = ease((h-161)/65)
        x = 317.8 + 24.1*q + 1.00*math.sin(tau*(u+.17))*(1-fall)
        phase = 2.72*u + .19*math.sin(tau*(u-.12)) + .36*(1-fall)*(u-.75)
        y = (-177.6 + 4.25*math.cos(tau*phase) +
             .85*math.cos(2*tau*phase+.35) + 1.8*math.sin(tau*(1.12*u+(h-137)/116)))
        # Fan of slack fed into the tie from the broad upper panel. One fold
        # turns back on an oblique bias, its neighbour disappears halfway up.
        band = math.exp(-((h-153.)/26.)**2)
        ridge = .37+.0058*(h-126.)
        crest = math.exp(-((u-ridge)/.118)**2)
        y += band*(3.95*crest-2.35*math.exp(-((u-ridge-.125)/.073)**2))
        x -= 1.38*band*crest
        y += 1.65*math.exp(-((h-140.)/15.)**2-((u-(.79-.0066*(h-143.)))/.095)**2)
        # In the upper header, each sewn tab pulls the sheet back to its ring.
        pin = ease((h-210.)/19.)
        anchor_wave = math.cos(tau*(x-298.)/10.)
        y = (1-pin)*y + pin*(-175.5 + 2.1*anchor_wave)
        # Bias drape: the centre sags independently of the two bound selvedges.
        sag = -4.8*math.exp(-((h-148.)/21.)**2)*(1-q*q)*(.65+.35*math.cos(tau*(u-.21)))
        height = h + release*sag + pin*(-1.45+1.45*anchor_wave)
        # Slack above the web makes a rounded, diagonal compression fold.
        roll = (1-q*q)*math.exp(-((h-(127.+5.*q))/3.4)**2)
        y += 2.35*roll
    else:
        release = ease((113.9-h)/35.)
        x = 319.1 + 17.1*q + 1.2*math.sin(tau*(1.3*u+.09))
        y = -173.1 + 3.65*math.cos(tau*(2.31*u+.11)) + .78*math.cos(tau*(3.65*u+.13))
        # Turned hem: low left tip, lifted inner fold, and a shorter back corner.
        lift = ease((110.-h)/28.)
        height = h + lift*(.8*q + 3.05*math.exp(-((u-.44)/.21)**2) -
                           1.95*math.exp(-((u-.19)/.22)**2) + 2.35*u +
                           1.2*math.exp(-((u-.98)/.16)**2))
    xy = (1-release)*(np.array([319.8,-177.25])+f) + release*np.array([x,y])
    return np.array([xy[0],xy[1],height])


pts, uvs, faces = [], [], []
def grid(patch, coords):
    offset = len(pts)
    stride = len(patch[0])
    for line, tex in zip(patch, coords):
        pts.extend(line)
        uvs.extend(tex)
    for j in range(len(patch)-1):
        for i in range(stride-1):
            k = offset+j*stride+i
            faces.append((k,k+1,k+stride+1,k+stride))


# UV0 is a full cut panel. Reinforcing tapes reuse a neutral strip of that
# same canvas at the same texel density, so they also get correctly sized yarn.
us = np.unique(np.r_[np.linspace(0,1,77),.009,.021,.979,.991])
heights = np.unique(np.r_[np.linspace(82,229,43),82.45,83.7,84.4,110.5,113.9,117,120.1,
                           122,124,126,128,130.5,133.,221.9,223.2,226.6,228.5])
sheet, tex = [], []
for h in heights:
    line, coords = [], []
    for u in us:
        p = section(u,h)
        # Small turned edges, below the highlight scale of a rigid piping.
        p[1] += .11*(math.exp(-((h-83.7)/.56)**2)+math.exp(-((min(u,1-u)-.016)/.009)**2))
        line.append(p)
        coords.append((u,.94*(h-82.)/147.))
    sheet.append(line)
    tex.append(coords)
grid(sheet,tex)
sheet_points, sheet_faces = len(pts), len(faces)
# Cover the reverse at the hems with short folded returns; they can be seen
# obliquely through the tucked edges at the bottom.
for j,sgn in [(0,1),(-1,-1)]:
    edge = [p[j] for p in sheet]
    grid([[p,p+(.10*sgn,-.23,.03),p+(.56*sgn,-.32,.08)] for p in edge],
         [[tex[k][j],(.035,tex[k][j][1]),(.042,tex[k][j][1])] for k in range(len(edge))])
grid([sheet[0],[p+(0,-.22,.28) for p in sheet[0]],[p+(0,-.34,1.42) for p in sheet[0]]],
     [tex[0],[(u,.003) for u in us],[(u,.00965) for u in us]])

# Webbing changes direction around each ring's lower wire. The two broad
# sewn ends lie on the real front and back surfaces of the header.
for rx,ry,rz in rings:
    offset_u = (rx-317.8)/48.2 + .5
    path = [(223.8,0.,-1.8),(228.3,0.,-1.75),(231.,-.20,-1.25),
            (233.3,-.25,-1.12),(234.4,-.20,-.73),(234.72,-.15,0.),
            (234.45,-.2,.74),(233.5,-.23,1.03),(231.,-.28,1.22),
            (228.3,0.,1.68),(223.8,0.,1.78)]
    tape, tab_uv = [], []
    for i,(z,dy,dx) in enumerate(path):
        below = ease((232.-z)/5.5)
        back = -1. if i<5 else 1.
        line, patch_uv = [], []
        for k in (-1.,-.5,0.,.5,1.):
            # Both ends are stitched flush across the bowed cloth, not
            # triangles bridging the space in front of the ring.
            body = section(offset_u+k*1.94/48.2,min(z,229.))
            body[1] += back*.13
            wire = np.array((rx+dx,ry+dy+.85*k,z))
            line.append((1-below)*wire+below*body)
            patch_uv.append((.45+.027*k,.947+min(z-223.8,7.15)/147.))
        tape.append(line)
        tab_uv.append(patch_uv)
    grid(tape,tab_uv)

points = np.asarray(pts)
tie_lift = 0.
if CENTERED:
    # Move the cinch and its folds as a unit. The sewn hem and header keep
    # their exact positions. A short eased transition avoids a kink at the web.
    previous = np.load(SOURCE/"part_00160.npz")["pointsUE"]
    assert np.allclose(points,previous,rtol=0,atol=1e-6)
    hem,top = float(previous[:,2].min()),float(previous[:,2].max())
    tie_lift = (hem+top)*.5-tie_z
    def transition(h,lo,hi):
        t=np.clip((h-lo)/(hi-lo),0.,1.)
        r=.12
        return np.where(t<r,t*t/(2*r),np.where(t>1-r,1-r-(1-t)**2/(2*r),t-r*.5))/(1-r)
    def lift_at(h):
        return tie_lift*transition(h,85.,112.5)*(1.-transition(h,121.5,215.5))
    uvs = np.asarray(uvs)
    cut_height = 82.+uvs[:,1]*147./.94
    displacement = lift_at(cut_height)
    points[:,2] += displacement
    # Keep yarn density in the released lower half of the curtain.
    uvs[:,1] += displacement*.94/147.

    belt = bpy.data.objects["part_00161"]
    belt_spec = spec["assets"][belt.name]
    old_coords = np.array([v.co[:] for v in belt.data.vertices])
    for v in belt.data.vertices:
        v.co.z += tie_lift
    new_coords = np.array([v.co[:] for v in belt.data.vertices])
    rigid_error = float(np.abs(new_coords-old_coords-(0.,0.,tie_lift)).max())
    assert rigid_error < .00003
    local = new_coords*(1,-1,1)-np.asarray(belt_spec["pivot"])
    belt_spec["bounds"]=[local.min(0).tolist(),local.max(0).tolist()]
    spec["waistCenterZ"] = tie_z+tie_lift
    spec["tiePlacement"] = dict(previousCenterZ=tie_z,centerZ=tie_z+tie_lift,liftCm=tie_lift,
                                 clothTopZ=top,clothHemZ=hem,rigidWebErrorCm=rigid_error)
    assert np.array_equal(previous[:,:2],points[:,:2])
    fixed=(cut_height<=85.)|(cut_height>=215.5)
    assert np.allclose(previous[fixed],points[fixed],rtol=0,atol=1e-6)
    assert np.isclose(points[:,2].min(),hem) and np.isclose(points[:,2].max(),top)
    assert np.allclose(displacement[(cut_height>=112.5)&(cut_height<=121.5)],tie_lift)
mesh = bpy.data.meshes.new("K01_Gathered_Canvas")
mesh.from_pydata((points*(1,-1,1)).tolist(),[],faces)
mesh.materials.append(mat)
mesh.update()
for layer_name in ("UVMap","SourceProjection"):
    uv = mesh.uv_layers.new(name=layer_name)
    for p in mesh.polygons:
        p.use_smooth = True
        for k in p.loop_indices:
            uv.data[k].uv = uvs[mesh.loops[k].vertex_index]
mesh.uv_layers.active_index = 0
cloth.data = mesh
mesh.calc_loop_triangles()
tri = np.array([tuple(t.vertices) for t in mesh.loop_triangles],dtype=np.int32)
geo = spec["assets"]["part_00160"]
geo.update(triangles=len(tri),bounds=[points.min(0).tolist(),points.max(0).tolist()],
           bindings={"mat_0023":"/Game/Wayfarer/BunkCurtain755/M_K01_BerthCanvas"})
np.savez_compressed(OUT/"part_00160.npz",pointsUE=points,faces=tri,indices=np.zeros(len(tri),dtype=np.int16),slots=np.array(["mat_0023"]))
spec["curtainTopZ"] = float(points[:,2].max())
(OUT/"geometry.json").write_text(json.dumps(spec,indent=2),encoding="utf8")

# Verify the folded low edge against the actual stock bedspread, not its box.
sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
import fbx2json
bed = rows["part_01296"]
root,_ = fbx2json.parse(str(LAB/"SourceData/FBX"/bed["fbx"]),use_namedtuple=True)
g = next(g for o in root.elems if o.id==b"Objects" for g in o.elems
         if g.id==b"Geometry" and g.props[1].split(b"\0")[0]==b"part_01296")
raw = {c.id:c.props[0] for c in g.elems if c.id in (b"Vertices",b"PolygonVertexIndex")}
bv = np.asarray(raw[b"Vertices"]).reshape(-1,3)*(100,-100,100)+bed["origin"]
bf,face = [],[]
for i in raw[b"PolygonVertexIndex"]:
    face.append(i if i>=0 else -i-1)
    if i<0:
        bf.append(face)
        face=[]
bedtree = BVHTree.FromPolygons(bv.tolist(),bf)
curtree = BVHTree.FromPolygons(points.tolist(),tri.tolist(),all_triangles=True)
low = points[tri][points[tri][:,:,2].min(axis=1)<103]
probes = np.vstack([points[points[:,2]<103],low.mean(1),(low[:,0]+low[:,1])*.5,
                    (low[:,1]+low[:,2])*.5,(low[:,2]+low[:,0])*.5])
clear=[]
for x,y,z in probes:
    hit,*_ = bedtree.ray_cast(Vector((x,y,116)),Vector((0,0,-1)),85)
    if hit is not None:
        clear.append(z-hit.z)
body = BVHTree.FromPolygons(points[:sheet_points].tolist(),faces[:sheet_faces])
cross = [(a,b) for a,b in body.overlap(body) if a<b and not set(faces[a]).intersection(faces[b])]
fit={"bedTriangleIntersections":len(curtree.overlap(bedtree)),"verticalSamplesOverQuilt":len(clear),
     "leastSampledVerticalClearanceCm":round(float(min(clear)),3) if clear else None,
     "unsewnBodySelfIntersections":len(cross),"beltCentreUE":[319.8,-177.25,tie_z+tie_lift],
     "sectionArcLengthsCm":{str(round(float(z+lift_at(z)),2) if CENTERED else z):round(float(np.linalg.norm(np.diff([section(u,z) for u in us],axis=0),axis=1).sum()),2)
                            for z in (117,145,185,225)}}
(OUT/"fit.json").write_text(json.dumps(fit,indent=2),encoding="utf8")
assert fit["bedTriangleIntersections"]==0 and (not clear or min(clear)>0) and not cross,fit

bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-BunkCurtain-A.blend"))
for obj in ([cloth,belt] if CENTERED else [cloth]):
    row=spec["assets"][obj.name]
    origin = np.asarray(row["pivot"])*(1,-1,1)
    for v in obj.data.vertices:
        v.co = (np.asarray(v.co)-origin)/100
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(FBX/(Path(row["asset"]).name+".fbx")),use_selection=True,
                             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
if not CENTERED:
    belt_file=Path(spec["assets"]["part_00161"]["asset"]).name+".fbx"
    shutil.copyfile(OLD/"fbx"/belt_file,FBX/belt_file)
print("CANVAS",geo["triangles"],fit)
