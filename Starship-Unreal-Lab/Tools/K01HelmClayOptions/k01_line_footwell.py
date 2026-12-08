"""Give the pedal well its own non-slip deck finish and shielded inspection light."""
import math
import bpy
from mathutils import Vector
from detail_measure import pieces
from k01_working_light import Coating, DATUM


def build():
    rack=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    deck=[p for p in pieces(rack) if p.mat=="metalDark"
          and abs(p.xyz[:,2].max()-37.4)<.012 and abs(p.xyz[:,0].min()-773)<.012
          and abs(p.xyz[:,0].max()-845)<.012 and (p.xyz[:,1].max()-p.xyz[:,1].min())>97.5]
    if len(deck)!=1:
        raise ValueError("Expected one original pedal well tray below the two heel inserts")
    m=bpy.data.materials.new("Pedal well | bonded charcoal phenolic grit")
    m.diffuse_color=(.067,.068,.060,1);m.use_nodes=True
    graph=Coating(m,bpy.data.objects[DATUM]);bsdf=graph.surface
    bsdf.inputs["Roughness"].default_value=.82
    bsdf.inputs["Metallic"].default_value=.015
    bsdf.inputs["Specular IOR Level"].default_value=.22
    grains=graph.noise(13.4,2.4,"Half-millimetre rail grit aggregate")
    binder=graph.noise(.34,2.5,"Uneven aggregate loading")
    deposited=graph.blend(binder,(.051,.054,.05,1),(.098,.103,.086,1),"Dark two-part floor coating")
    pale=graph.rescale(grains,.65,.78,.0,.26,"Scattered light-catching grains")
    graph.link(graph.blend(pale,deposited,(.24,.227,.196,1),"Mineral tops breaking through binder"),
               bsdf.inputs["Base Color"])
    rough=graph.rescale(grains,.22,.82,.72,.91,"Grit roughness")
    heel=graph.zones([((803,sgn*24,37.4),(21,10.6,1.4)) for sgn in (-1,1)])
    graph.link(graph.blend(heel,rough,.57,"Gradual burnishing at heel margin"),bsdf.inputs["Roughness"])
    high=graph.rescale(grains,.38,.7,0.,1.,"Embedded grit height")
    graph.bump(high,.045,.38)
    rack.data.materials.append(m)
    last=len(rack.data.materials)-1
    for f in deck[0].faces:
        rack.data.polygons[f].material_index=last
    lamp=bpy.data.objects["Footwell lamp | switchable inspection strip"]
    aim=Vector((830,0,52))
    lamp.rotation_euler=(aim-lamp.location).to_track_quat("-Z","Y").to_euler()
    lamp.data.spread=math.radians(100)
    emission=next(n for n in bpy.data.materials["Footwell | recessed warm diffuser"].node_tree.nodes
                  if n.type=="BSDF_PRINCIPLED").inputs["Emission Strength"]
    def set_level(data,path,level):
        driver=next(fc for fc in data.animation_data.drivers if fc.data_path==path).driver
        power_var=driver.variables[0].name
        driver.expression=f"{level}*{power_var}"
    set_level(lamp.data,"energy",5800)
    set_level(emission.id_data,emission.path_from_id("default_value"),2.2*5800/15500)
    lamp["aimPointHullCm"]=list(aim)
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
