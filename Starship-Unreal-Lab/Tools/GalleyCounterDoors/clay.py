"""Four neutral views of the actual closed galley meshes, including their installed neighbours."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1];EV=LAB/"Automation/Evidence"
OUT=EV/"K01GalleySinkStudy/lower-cabinets/closed-detail"
rim_views="--flush-drainboard" in sys.argv
one_top="--unified-worktop" in sys.argv
front_c="--front-c" in sys.argv
right_pulls="--right-pulls" in sys.argv
if rim_views:OUT=OUT.parent/"flush-drainboard"
if one_top:OUT=OUT.parent/"unified-worktop"
if front_c:OUT=OUT.parent/"front-c-louvers"
if front_c and "--lip-finish" in sys.argv:OUT=OUT/"lip-finish"
if right_pulls:OUT=OUT.parent/"front-c-louvers/right-edge-pulls"
BASE=EV/"K01GalleySinkStudy/fixed-a/fit-r2"
LOCKERS=EV/"K01CabinLockers760"
assembly="K01-Galley-Unified-Worktop.blend" if one_top else "K01-Galley-Closed-Detail.blend"
if front_c:assembly="K01-Galley-Front-C.blend"
if right_pulls:assembly="K01-Galley-Right-Pulls.blend"
bpy.ops.wm.open_mainfile(filepath=str(OUT/assembly))
sys.path.insert(0,str(LAB/"Tools/GalleySinkA"))
from stock_cut import source_surface
rows={r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
def append(file,names):
    with bpy.data.libraries.load(str(file),link=False) as (src,dst):
        assert set(names)<=set(src.objects);dst.objects=names
    for obj in dst.objects:bpy.context.collection.objects.link(obj)
append(BASE/'K01-Galley-Fixed-Tap-A.blend',['part_00162','part_01331','part_01332','part_01333'])
missing_pulls=[k for k in ('part_01334','part_01335') if k not in bpy.context.scene.objects]
if missing_pulls:append(LOCKERS/'K01-CabinetFronts-A.blend',missing_pulls)
for n in (163,165,166,168,170,1385,1386,1387,1388,1393,1394,1395,1396):
    key=f'part_{n:05d}'
    if key in bpy.context.scene.objects:continue
    r=rows[key];tri,ns,_=source_surface(LAB,r)
    vv,ii=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata(vv.tolist(),[],ii.reshape(-1,3).tolist());mesh.update()
    for poly in mesh.polygons:poly.use_smooth=True
    mesh.normals_split_custom_set(ns.reshape(-1,3).tolist())
    mat=bpy.data.materials.get(r['slots'][0]) or bpy.data.materials.new(r['slots'][0]);mesh.materials.append(mat)
    bpy.context.collection.objects.link(bpy.data.objects.new(key,mesh))
scene=bpy.context.scene
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.threads_mode="FIXED";scene.render.threads=6
scene.render.resolution_x=820;scene.render.resolution_y=540;scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.world=bpy.data.worlds.new("Grey studio");scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.25,.25,.25,1)
for m in bpy.data.materials:
    m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF')
    if not sh: continue
    tone={'mat_0000':.24,'mat_0018':.32,'mat_0020':.54,'mat_0001':.48,'mat_0002':.42}.get(m.name.split('.')[0],.44)
    sh.inputs['Base Color'].default_value=(tone,tone,tone,1)
    sh.inputs['Metallic'].default_value=.22;sh.inputs['Roughness'].default_value=.36
def vec(p):return Vector((p[0],-p[1],p[2]))
def point(ob,target):ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Inspection camera',bpy.data.cameras.new('Ortho'));scene.collection.objects.link(cam)
cam.data.type='ORTHO';cam.data.clip_end=1600;scene.camera=cam
lights=[]
for name,power,size in [('Key',290000,105),('Fill',205000,115),('Edge',190000,90)]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape="DISK";data.size=size
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);lights.append(ob)
folder=OUT/'clay';folder.mkdir(exist_ok=True)
def shot(name,target,offset,width,isolated=()):
    for ob in scene.objects:
        if ob.type=='MESH':ob.hide_render=bool(isolated) and ob.name not in isolated
    ctr=vec(target);cam.location=ctr+vec(offset);point(cam,ctr);cam.data.ortho_scale=width
    for light,delta in zip(lights,[(-90,110,130),(105,75,60),(-45,-95,115)]):
        light.location=ctr+vec(delta);point(light,ctr)
    scene.render.filepath=str(folder/(name+'.png'));bpy.ops.render.render(write_still=True)
if right_pulls:
    leaves=('part_00169','part_00171')
    blades=tuple(f'part_{n:05d}' for n in range(1336,1340))
    hardware=tuple(f'part_{n:05d}' for n in (168,170,1334,1335,1418,1419,1420,1421))
    shot('installation',(-64,-194,55),(12,205,33),169,leaves+blades+hardware)
    shot('grip-on-door',(3.5,-190,63),(43,41,10),32,(leaves[0],'part_01334'))
    shot('grip-back',(3.5,-190,63),(36,-36,13),29,('part_01334',))
elif front_c:
    leaves=('part_00169','part_00171')
    blades=tuple(f'part_{n:05d}' for n in range(1336,1340))
    fittings=tuple(f'part_{n:05d}' for n in (168,170,1334,1335,1418,1419,1420,1421))
    shot('front-assembly',(-64,-194,55),(15,205,36),169,leaves+blades+fittings)
    shot('louver-underside',(-102,-192,43),(56,113,-47),68,(leaves[1],)+blades)
    shot('sink-press',(-24,-192,49),(-75,115,52),81,(leaves[0],fittings[2],fittings[4],fittings[5]))
elif one_top:
    shot('assembled',(-65,-246,110),(40,207,105),233)
    shot('overhead',(-65,-249,112),(7,65,170),225)
    shot('formed-sheet',(-65,-249,105),(74,148,100),241,('part_00167',))
elif rim_views:
    shot('installed-low',(-12,-246,108),(49,113,28),88)
    shot('installed-top',(-19,-246,109),(62,115,127),91)
    shot('isolated-profile',(-16,-246,99.5),(49,110,37),96,('part_00167',))
else:
    shot('assembled',(-65,-244,70),(73,216,103),214)
    shot('wet-side',(-22,-245,113),(62,115,127),99)
    shot('door-and-vents',(-111,-192,49),(-40,115,33),77)
    shot('hinge',(-133.5,-192,72.),(18,46,17),22,('part_01421',))
