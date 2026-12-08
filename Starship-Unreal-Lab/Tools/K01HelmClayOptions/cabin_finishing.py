"""Cockpit finishes and service fittings for the complete, closed K-01 cabin. Units: cm."""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix
from detail_measure import deck, frame

def image_input(nodes,links,path,coords,scale):
    image=bpy.data.images.load(str(path),check_existing=True)
    image.colorspace_settings.name="Non-Color"
    if not image.packed_file:image.pack()
    mapping=nodes.new("ShaderNodeVectorMath")
    mapping.operation="SCALE"
    links.new(coords,mapping.inputs[0])
    mapping.inputs["Scale"].default_value=scale
    tex=nodes.new("ShaderNodeTexImage")
    tex.image=image
    tex.projection="BOX"
    tex.projection_blend=.22
    links.new(mapping.outputs[0],tex.inputs[0])
    return tex.outputs["Color"]

def contact_mask(nodes,links,pos,marks):
    """Smooth elliptical fields in hull space, attached to actual hand positions."""
    masks=[]
    for center,radii in marks:
        delta=nodes.new("ShaderNodeVectorMath"); delta.operation="SUBTRACT"
        links.new(pos,delta.inputs[0]); delta.inputs[1].default_value=center
        size=nodes.new("ShaderNodeVectorMath");size.operation="DIVIDE"
        links.new(delta.outputs[0],size.inputs[0]);size.inputs[1].default_value=radii
        norm=nodes.new("ShaderNodeVectorMath");norm.operation="LENGTH"
        links.new(size.outputs[0],norm.inputs[0])
        fade=nodes.new("ShaderNodeMapRange");fade.interpolation_type="SMOOTHERSTEP"
        links.new(norm.outputs["Value"],fade.inputs["Value"])
        for name,value in (("From Min",.27),("From Max",1.24),("To Min",1.),("To Max",0.)):
            fade.inputs[name].default_value=value
        masks.append(fade.outputs[0])
    value=masks[0]
    for other in masks[1:]:
        mx=nodes.new("ShaderNodeMath");mx.operation="MAXIMUM"
        links.new(value,mx.inputs[0]);links.new(other,mx.inputs[1]);value=mx.outputs[0]
    return value

def surface_finish(mat,scan,scale,tone,rough_range,abrasion,marks=()):
    tree=mat.node_tree;nodes,links=tree.nodes,tree.links
    p=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    pos=nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    micro=image_input(nodes,links,scan,pos,scale)
    def mapped(data,low,high):
        n=nodes.new("ShaderNodeMapRange")
        links.new(data,n.inputs["Value"])
        n.inputs["To Min"].default_value=low;n.inputs["To Max"].default_value=high
        return n.outputs["Result"]
    rough=mapped(micro,*rough_range)
    # Preserve pigmented base colour throughout the coating. Only surfaces
    # touched repeatedly polish smooth; texture outside is mainly specular.
    dirt=nodes.new("ShaderNodeMixRGB");links.new(micro,dirt.inputs[0])
    dirt.inputs[1].default_value=tuple(c*.96 for c in tone)+(1,)
    dirt.inputs[2].default_value=tuple(c*1.04 for c in tone)+(1,)
    links.new(dirt.outputs[0],p.inputs["Base Color"])
    if marks:
        weight=contact_mask(nodes,links,pos,marks)
        mix=nodes.new("ShaderNodeMixRGB")
        links.new(weight,mix.inputs[0]);links.new(rough,mix.inputs[1])
        mix.inputs[2].default_value=(abrasion,abrasion,abrasion,1)
        rough=mix.outputs[0]
    links.new(rough,p.inputs["Roughness"])

def fittings(scene):
    group=bpy.data.collections.new("K01 | display mounting and task lighting")
    scene.collection.children.link(group)
    screen=bpy.data.objects["mfd-0-attitude"]
    origin,ax=frame(screen)
    def at(p):return Vector(origin+np.array(p)@ax)
    dark=bpy.data.materials["E2 | black anodised alloy"]
    steel=bpy.data.materials["E2 | bead blasted alloy"]
    bronze=bpy.data.materials["heat"]
    elast=bpy.data.materials["E2 | nitrile seals"]
    def profile(name,loops,mat,smooth=False):
        n=len(loops[0]);verts=[at(pt) for row in loops for pt in row]
        faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
               for j in range(len(loops)-1) for i in range(n)]
        faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
        m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.materials.append(mat);m.update()
        o=bpy.data.objects.new(name,m);group.objects.link(o)
        if smooth:
            for f in m.polygons[:-2]:f.use_smooth=True
        return o
    def outline(cx,cy,w,h,r,z):
        points=[]
        for x,y,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
            for i in range(7):
                a=math.radians(start+i*15)
                points.append((cx+x*(w/2-r)+r*math.cos(a),cy+y*(h/2-r)+r*math.sin(a),z))
        return points
    def face_z(x,y):
        obj=bpy.data.objects["flight-cassette"]
        inv=obj.matrix_world.inverted()
        ok,p,_,_=obj.ray_cast(inv@at((x,y,30)),(inv.to_3x3()@-Vector(ax[2])).normalized())
        if not ok:raise ValueError(("Missing receiver on instrument chassis",x,y))
        return float(np.dot(np.array(obj.matrix_world@p)-origin,ax[2]))
    def barrel(name,x,y,z,span,rad,mat):
        return profile(name,[[(x+d,y+rad*math.cos(a),z+rad*math.sin(a))
                              for a in np.arange(32)*math.tau/32] for d in (-span/2,span/2)],mat,True)
    for side in (-1,1):
        # A stowed spring lever and a witness recess below the glass. Two tapered
        # ears and a separate cross pin give the lever a readable hinge axis.
        x=side*46; y=-33.8; z=face_z(x,y)
        profile("Panel extractor | recessed receiver lip",
                [outline(x,y,11.2,4.5,.72,z-.12),outline(x,y,11.2,4.5,.72,z+.12),
                 outline(x,y,10.8,4.10,.56,z+.26)],dark)
        profile("Panel extractor | thumb pocket",
                [outline(x,y,9.6,3.06,.5,z+.262),outline(x,y,9.3,2.83,.45,z+.282)],elast)
        for dx in (-3.6,3.6):
            profile("Panel extractor | forged side cheek",
                    [outline(x+dx,y+.05,1.25,2.9,.33,z+.20),
                     outline(x+dx,y+.58,1.03,1.6,.30,z+1.10)],steel)
        barrel("Panel extractor | captive pivot",x,y+.76,z+.98,8.45,.35,bronze)
        profile("Panel extractor | rolled finger return",
                [outline(x,y,5.55,2,.25,z+.52),outline(x,y-.36,5.64,2.12,.26,z+.86),
                 outline(x,y-.72,5.64,1.62,.22,z+1.06)],steel)
    # Install a hood under the bottom rail. The emitting strip sits inside
    # the channel; its separate area emitter illuminates the pedal pivots.
    y=-39.1;z=-5
    section=[(y+1.7,z-1.6),(y+1.7,z+2.2),(y-.46,z+2.2),
             (y-.46,z+1.92),(y+1.35,z+1.92),(y+1.35,z-1.27),(y-.45,z-1.27),(y-.45,z-1.6)]
    profile("Footwell light | folded shield",[[(x,u,v) for u,v in section] for x in (-22,22)],dark)
    glass=bpy.data.materials.new("Footwell | recessed warm diffuser");glass.use_nodes=True
    p=next(n for n in glass.node_tree.nodes if n.type=="BSDF_PRINCIPLED");p.inputs["Base Color"].default_value=(.72,.58,.39,1)
    p.inputs["Emission Color"].default_value=(1,.72,.44,1);p.inputs["Emission Strength"].default_value=2.2
    profile("Footwell light | opal strip",
            [[(x,y+.64,z-.99),(x,y+.72,z-.99),(x,y+.72,z+1.4),(x,y+.64,z+1.4)] for x in (-21.1,21.1)],glass)
    lamp=bpy.data.lights.new("Footwell lamp | switchable inspection strip","AREA")
    light=bpy.data.objects.new(lamp.name,lamp);group.objects.link(light)
    light.location=at((0,y-.65,z+.14))
    light.rotation_euler=(Vector((819,0,44))-light.location).to_track_quat("-Z","Y").to_euler()
    lamp.shape="RECTANGLE";lamp.size=41;lamp.size_y=2;lamp.energy=15500;lamp.color=(1,.78,.55)
    for owner,path,base in ((p.inputs["Emission Strength"],"default_value",2.2),(lamp,"energy",15500)):
        drive=owner.driver_add(path).driver
        v=drive.variables.new();v.name="pwr";v.targets[0].id_type="SCENE";v.targets[0].id=scene
        v.targets[0].data_path='["ground_power"]';drive.expression=f"{base}*pwr"

def build(scene):
    assets=Path(__file__).resolve().parents[3]/"Starship-Interior/assets/pbr"
    plate=assets/"blue_metal_plate_rough_2k.jpg"
    canvas=assets/"fabric_pattern_05_rough_1k.jpg"
    def point(side,p):
        origin,axes=deck(side);return origin+np.array(p)@axes
    zones=[(point(-1,(20,14,132)),(11,6,9)),(point(1,(4,6,123)),(9,9,5)),
           (point(1,(8,6,120)),(9,6,3)),(point(-1,(17,0,120)),(12,8,3))]
    for name,src,scale,tone,rng,polish,marks in [
        ("Deck finish | grey-green baked enamel, service polish",plate,.073,(.101,.130,.115),(.46,.60),.28,zones),
        ("Support finish | warm bead-blast conversion coat",plate,.089,(.198,.193,.161),(.39,.49),.32,()),
        ("Avionics finish | cold charcoal hard anodise",plate,.090,(.043,.061,.069),(.36,.46),.29,()),
        ("Coaming finish | low sheen black stipple",canvas,.16,(.027,.033,.030),(.66,.79),.53,()),
        ("Control finish | overmould with polished contact zones",canvas,.23,(.034,.041,.040),(.49,.64),.31,zones),
    ]:surface_finish(bpy.data.materials[name],src,scale,tone,rng,polish,marks)
    fittings(scene)

def cabin_trim(scene):
    assets=Path(__file__).resolve().parents[3]/"Starship-Interior/assets/pbr"
    scan=assets/"fabric_pattern_05_rough_1k.jpg"
    plate=assets/"blue_metal_plate_rough_2k.jpg"
    for name,src,scale,tone,rough in [
        ("Cabin | flax grey pin-grain headliner",scan,.095,(.255,.263,.237),(.66,.86)),
        ("Cabin | dark olive service panel",plate,.046,(.103,.137,.117),(.42,.54)),
        ("Cabin | warm grey glass-reinforced trim",plate,.066,(.21,.223,.201),(.54,.69)),
    ]:surface_finish(bpy.data.materials[name],src,scale,tone,rough,.39)
    # The original roof skin is at 242.50. The flange seats into it; light
    # passes through the punched web and hits the graphite backing 6 mm above.
    collection=bpy.data.collections["K01 | retained sidewall equipment"]
    alloy=bpy.data.materials["Cabin | charcoal anodised rail"]
    inner=bpy.data.materials["Cabin | compressed shadow seal"]
    face=bpy.data.materials["Cabin | warm grey glass-reinforced trim"]
    for sign in (-1,1):
        vs=[];fs=[];ms=[];keys={}
        def point(x,y,z):
            val=(round(x,5),round(sign*y,5),round(z,5))
            if val not in keys:keys[val]=len(vs);vs.append(val)
            return keys[val]
        def face_loop(ids,material):
            fs.append(tuple(ids if sign>0 else reversed(ids)));ms.append(material)
        x0,y0=688.,88.;cols,rows=26,7;step=1.2
        for j in range(rows):
            for i in range(cols):
                x=x0+i*step;y=y0+j*step;s=.5*step
                # Matching cell rings make a single sheet around every opening.
                rim=[point(x+dx*s,y+dy*s,241.62) for dx,dy in
                     ((-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0))]
                ring=[point(x+.263*math.cos(math.radians(225+k*45)),y+.263*math.sin(math.radians(225+k*45)),241.62) for k in range(8)]
                lip=[point(x+.230*math.cos(math.radians(225+k*45)),y+.230*math.sin(math.radians(225+k*45)),241.85) for k in range(8)]
                for k in range(8):
                    kk=(k+1)%8
                    face_loop([rim[k],ring[k],ring[kk],rim[kk]],0)
                    face_loop([ring[k],lip[k],lip[kk],ring[kk]],1)
        def corners(gap,z):
            return [point(x,y,z) for x,y in
                    [(x0-step/2-gap,y0-step/2-gap),(x0+(cols-.5)*step+gap,y0-step/2-gap),
                     (x0+(cols-.5)*step+gap,y0+(rows-.5)*step+gap),(x0-step/2-gap,y0+(rows-.5)*step+gap)]]
        q=corners(0.,241.62)
        for gap,z,idx in ((.68,241.67,0),(.91,241.79,1),(1.14,242.36,1),(1.67,242.38,0),(1.77,242.53,0)):
            w=corners(gap,z)
            for i in range(4):face_loop((q[i],w[i],w[(i+1)%4],q[(i+1)%4]),idx)
            q=w
        face_loop(corners(.1,242.24),2)
        mesh=bpy.data.meshes.new("Pressed perforated return")
        mesh.from_pydata(vs,[],fs);mesh.update()
        for m in (face,alloy,inner):mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index",ms)
        o=bpy.data.objects.new("Ceiling return | perforated acoustic face",mesh)
        collection.objects.link(o)
