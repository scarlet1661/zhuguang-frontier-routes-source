"""Design previews only. Load the 960 review rig in its stowed pose, with the original camera and lights."""
import bpy
import json
import math
import sys
from pathlib import Path

from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
reference = here / "grey.py"
text = reference.read_text(encoding="utf8")
stop = "    scene.render.filepath="
assert text.count(stop)==1
exec(compile(text.split(stop)[0], str(reference), "exec"), globals())
folder = model.out.parent / "front-options"
folder.mkdir(exist_ok=True)
scene.render.resolution_x,scene.render.resolution_y=2460,1470
scene.cycles.samples=22
base_mat=plate.data.materials[0]
edge_mat=plate.data.materials[2]
rubber=mat("刮尘胶唇",(.056,.061,.064))
bushing=mat("沉座",(.11,.12,.115))
slider=mat("可更换导块",(.19,.205,.20))

def prism(name, points, y0, y1, material, bevel=.10):
    n=len(points)
    verts=[(x/100,y/100,z/100) for y in (y0,y1) for x,z in points]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    part=obj(name,verts,faces)
    # Orient prism consistently for mirrored end blocks and for its bevel modifier.
    import bmesh
    bm=bmesh.new();bm.from_mesh(part.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(part.data);bm.free()
    part.data.materials.append(material)
    if bevel:
        mod=part.modifiers.new("压圆边","BEVEL");mod.width=bevel/100;mod.segments=3
        norm=part.modifiers.new("面法线","WEIGHTED_NORMAL");norm.keep_sharp=True
    return part

def folded_face(name, spans, station, material):
    # Horizontal folds catch the same studio lighting as the surrounding rim.
    verts=[];faces=[]
    for z,y in station:
        for x in spans:verts.append((x/100,y/100,z/100))
    for j in range(len(station)-1):faces.append((j*2,j*2+2,j*2+3,j*2+1))
    part=obj(name,verts,faces);part.data.materials.append(material)
    sol=part.modifiers.new("板厚","SOLIDIFY");sol.thickness=.002;sol.offset=0.
    return part

def end_fastener(x,z):
    circ=[(x+.70*math.cos(i*math.tau/10),z+.70*math.sin(i*math.tau/10)) for i in range(10)]
    prism("夹条紧固座",circ,82.35,82.71,bushing,.06)
    inset=[(x+.36*math.cos(i*math.tau/6),z+.36*math.sin(i*math.tau/6)) for i in range(6)]
    prism("埋头内六角",inset,82.70,82.74,rubber,0)

def fixed_mouth():
    # Fill the front of the beam around the clear aperture. Four planar spans
    # model the shared treatment in these previews without obscuring the pocket.
    for x0,x1,z0,z1 in ((-92.35,-73,-8.32,.49),(73,92.35,-8.32,.49),
                         (-73,73,-8.32,-6.10),(-73,73,-1.30,.49)):
        part=obj("梁端封边",[(x/100,.82,z/100) for x,z in ((x0,z0),(x0,z1),(x1,z1),(x1,z0))],[(0,1,2,3)])
        part.data.materials.append(base_mat)

def option_a():
    folded_face("活动下翻面板",(-72.65,72.65),
                [(-6.10,81.88),(-5.77,82.30),(-5.30,82.43),(-2.28,82.43),(-1.64,82.10),(-1.47,81.89)],base_mat)
    for s in (-1,1):
        pts=[(s*x,z) for x,z in ((73.28,-6.87),(90.4,-6.87),(92.28,-5.1),(92.28,-.70),(73.28,-.70))]
        prism("固定端面折边",pts,81.85,82.30,base_mat,.20)
        # Three tucked knuckles share the same hinge line along the lower hem.
    for x in (-56.,0.,56.):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.004,depth=.070,rotation=(0,math.pi/2,0),location=(x/100,.822,-.0605))
        bpy.context.object.data.materials.append(slider)

def option_b():
    # The end guides stay outside the full +/-72.67 cm moving assembly.
    for s in (-1,1):
        pts=[(s*x,z) for x,z in ((72.95,-6.58),(87.,-6.58),(91.8,-4.6),(91.8,-.48),(76.5,-.48),(72.95,-2.88))]
        prism("耐磨端靴",pts,81.84,82.68,slider,.24)
        end_fastener(s*81.,-3.43)
    for x0,x1 in [(-72.66,-24.3),(-24.1,24.1),(24.3,72.66)]:
        folded_face("上刮唇",(x0,x1),[(-3.52,82.03),(-2.49,81.82),(-1.24,81.73)],rubber)
        folded_face("下刮唇",(x0,x1),[(-6.03,81.79),(-5.06,81.89),(-3.93,82.03)],rubber)
    folded_face("上压条",(-72.84,72.84),[(-2.10,82.17),(-1.80,82.45),(-.80,82.45)],edge_mat)
    folded_face("下压条",(-72.84,72.84),[(-6.85,82.16),(-6.53,82.45),(-5.45,82.45)],edge_mat)

# Probe the as-exported mouth and both shoulders before drawing any alternatives.
coords=(__import__("numpy").array(deck.faces)[:,:,:3]-model.pivot).reshape(-1,3)
tree=BVHTree.FromPolygons(coords.tolist(),[(i,i+1,i+2) for i in range(0,len(coords),3)],all_triangles=True)
probe={}
for x,z in ((0,-4),(-83,-4),(83,-4),(0,-.8),(0,-7)):
    p=tree.ray_cast((x,86,z),(0,-1,0))[0];probe[str((x,z))]=round(p.y,2) if p else None
def render(label):
    scene.render.filepath=str(folder/(label+".png"))
    bpy.ops.render.render(write_still=True)
if not (folder/"current.png").exists():render("current")
for label,design in (("a",option_a),("b",option_b)):
    existing=set(scene.objects);fixed_mouth();design();render(label)
    for part in set(scene.objects)-existing:bpy.data.objects.remove(part,do_unlink=True)
points=[world_to_camera_view(scene,cam,Vector((x/100,y/100,z/100))) for x in (-95,95) for y in (77,83) for z in (-9,4)]
w,h=scene.render.resolution_x,scene.render.resolution_y
crop=[round(min(v.x for v in points)*w)-75,round((1-max(v.y for v in points))*h)-105,round(max(v.x for v in points)*w)+85,round((1-min(v.y for v in points))*h)+54]
(folder/"review.json").write_text(json.dumps(dict(crop=crop,baselineSolidRayYcm=probe,reference="MAIN960 grey-stowed camera and lighting",purpose="design preview only"),indent=2))

