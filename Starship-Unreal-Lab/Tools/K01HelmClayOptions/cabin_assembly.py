"""Assemble the editable interiors on the frozen flight deck and prepare dock lighting."""
import math
from pathlib import Path
import sys
import os
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).parent))
import cabin_finishing, cabin_liners, cabin_seatwell, cabin_side_equipment, cabin_entry

scene=bpy.context.scene
root=Path(bpy.data.filepath).parent.parent
out=root/"full-cabin"
out.mkdir(exist_ok=True)

def setup_dock():
    """A lit service entrance at human scale on the existing hangar door."""
    stage=bpy.data.collections["Photographic stage | hangar shell and practicals"]
    def mat(name,rgb,rough,metal=0,glow=0):
        m=bpy.data.materials.new(name);m.use_nodes=True
        p=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value=(*rgb,1)
        p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
        if glow:p.inputs["Emission Color"].default_value=(*rgb,1);p.inputs["Emission Strength"].default_value=glow
        return m
    edge=mat("Dock | folded steel and guide track",(.087,.12,.13),.52,.59)
    recess=mat("Dock | seal in shadow",(.033,.044,.044),.72)
    printmat=mat("Dock | stencilled paint",(.54,.55,.48),.76)
    amber=mat("Dock | amber telltale lens",(.9,.32,.055),.27,.04,1.5)
    enamel=mat("Dock | service entrance enamel",(.135,.193,.181),.56,.24)
    def block(name,center,dims,m,r=0):
        x,y,z=center;dx,dy,dz=(d/2 for d in dims)
        v=[(x+a*dx,y+b*dy,z+c*dz) for c in (-1,1) for b in (-1,1) for a in (-1,1)]
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(v,[],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
        mesh.materials.append(m);mesh.update()
        obj=bpy.data.objects.new(name,mesh);stage.objects.link(obj)
        if r:
            b=obj.modifiers.new("Pressed edge","BEVEL");b.width=r;b.segments=3
            b.harden_normals=True;obj.modifiers.new("Panel normals","WEIGHTED_NORMAL")
        return obj
    def stencil(word,center,size,material):
        cu=bpy.data.curves.new(word,"FONT");cu.body=word;cu.size=size;cu.align_x="CENTER"
        obj=bpy.data.objects.new("Dock marking | "+word,cu);stage.objects.link(obj)
        obj.location=center
        obj.rotation_euler=(math.pi/2,0,-math.pi/2)
        cu.materials.append(material)
    block("Dock | overlap at centre",(3012,0,290),(9,12,947),edge,1.5)
    for side in (-1,1):
        for z in (-109,259,623):
            block("Dock | door keeper",(3008,side*12,z),(8,25,9),edge,1.3)
        for k in range(5):
            block("Dock | pressed sheet join",(3019,side*565,-141+k*183),(3.8,997,2.8),recess,.53)
        for x in (1790,2150,2500):
            for j in range(9):
                block("Apron | recessed drainage slot",(x+6*j,side*286,-181.85),(2.8,20,.22),recess)
    # Separate a 2-m access leaf from the large hangar shutter using a reveal,
    # raised frame and panic bar. Only service identifiers face the flight deck.
    block("Dock | personnel jamb",(3008,700,-63),(18,116,239),edge,3)
    block("Dock | recessed seal",(2998,700,-63),(4,108,229),recess,2)
    block("Dock | inset personnel leaf",(2994,700,-63),(5,101,223),enamel,1.6)
    block("Dock | service door glazing rebate",(2990,700,-9),(4,62,31),edge,2)
    block("Dock | service door glazing",(2987,700,-9),(2,55,24),recess,2)
    block("Dock | push rail",(2986,700,-86),(5,82,5),edge,1.)
    for side in (-1,1):
        block("Dock | signal housing",(3005,side*982,163),(22,18,43),edge,2)
        block("Dock | signal lens",(2992,side*982,173),(5,11,13),amber,2)
        block("Dock | lateral hangar enclosure",(1320,side*1480,380),(3580,60,1160),enamel)
        for station in (-280,280,840,1400,1960,2520,3080):
            block("Dock | structural bay column",(station,side*1440,357),(24,33,1090),edge,1.5)
            block("Dock | bay runway",(station+261,side*1435,384),(518,18,19),edge,1.6)
    stencil("01",(3017,-650,198),161,printmat)
    stencil("QIMING   /   BAY 01",(3017,-658,163),17,printmat)
    stencil("PERSONNEL",(2990,700,69),11,printmat)
    env=Path(bpy.utils.system_resource("DATAFILES"))/"studiolights/world/city.exr"
    tree=scene.world.node_tree
    im=tree.nodes.new("ShaderNodeTexEnvironment");im.image=bpy.data.images.load(str(env));im.image.pack()
    bg=next(n for n in tree.nodes if n.type=="BACKGROUND")
    tree.links.new(im.outputs["Color"],bg.inputs["Color"])
    bg.inputs["Strength"].default_value=.29
    wash=bpy.data.lights.new("Dock | broad doorway bounce","AREA")
    obj=bpy.data.objects.new(wash.name,wash);stage.objects.link(obj)
    obj.location=(1095,145,288)
    obj.rotation_euler=(Vector((630,-72,126))-obj.location).to_track_quat("-Z","Y").to_euler()
    wash.shape="RECTANGLE";wash.size=205;wash.size_y=155
    wash.energy=8900000;wash.color=(.94,.96,1)

baseline=os.environ.get("K01_ROOM_BASELINE")=="1"
if not baseline:
    cabin_finishing.build(scene)
    cabin_liners.build(scene)
    cabin_entry.build(scene)
    cabin_seatwell.build(scene)
    cabin_side_equipment.build(scene,out)
    cabin_finishing.cabin_trim(scene)
    for ob in scene.objects:
        if ob.type=="LIGHT" and ob.name.startswith("Liner | reading practical"):
            ob.data.energy=104000
            target=Vector((ob.location.x+42,-ob.location.y*.7,122))
            ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
            ob.data.color=(1,.87,.73)
setup_dock()
scene.camera=bpy.data.objects["Pilot | original eye looking down"]
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
if not baseline:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"K01-full-cabin.blend"),compress=True)
