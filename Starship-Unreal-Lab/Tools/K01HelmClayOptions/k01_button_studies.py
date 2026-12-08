"""Alternative physical secondary-page selectors for the K-01 freight cockpit, in ship cm."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Matrix, Vector


style, dest = sys.argv[sys.argv.index("--")+1:]
root=Path(dest)
root.mkdir(parents=True,exist_ok=True)
collection=bpy.data.collections.new("K01 | " + style + " cabin page selection study")
bpy.context.scene.collection.children.link(collection)


def material(name, rgb, rough, metal=0):
    m=bpy.data.materials.new("Page controls | "+name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    shader=next(node for node in m.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value=m.diffuse_color
    shader.inputs["Roughness"].default_value=rough
    shader.inputs["Metallic"].default_value=metal
    return m


coat=material("ceramic charcoal",(.071,.091,.094),.46,.58)
ring=material("satin gunmetal",(.21,.234,.226),.39,.76)
seal=material("black bellows",(.013,.018,.019),.65)
nav=material("glove key grey",(.229,.259,.241),.52,.07)
berth=material("berth grey-green",(.144,.218,.202),.52,.07)
chosen=material("translucent aqua index",(.18,.69,.57),.29)
p=next(node for node in chosen.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
p.inputs["Emission Color"].default_value=(.16,.70,.52,1)
p.inputs["Emission Strength"].default_value=.55
letter=material("pad-printed ivory",(.78,.80,.69),.50)
font=bpy.data.fonts.load("C:/Windows/Fonts/msyh.ttc",check_existing=True)


def rounded(w,h,r):
    return [(x+r*math.cos(math.radians(a+90*i/6)),y+r*math.sin(math.radians(a+90*i/6)))
            for x,y,a in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270))
            for i in range(7)]


def at(side,u,v,z):
    # u is pilot's right; v points away from pilot. The port shelf tucks
    # under the existing console lip, the starboard unit seats on the cast tongue.
    if side=="left":
        # The fixed throttle worktop is swept 25 degrees toward the pilot.
        # Pick an unoccupied bay behind the two lever travel wells.
        a=math.radians(25);u+=5.8;v-=8.75
        return Vector((749+math.sin(a)*u+math.cos(a)*v,
                       95-math.cos(a)*u+math.sin(a)*v,118.80+z))
    x=795.3+v
    return Vector((x,-41.5-.137*(x-772)-u,105.52+.128*v+z))


def skin(name,layers,materials,ids=None):
    vs=sum(layers,[])
    n=len(layers[0]);fs=[];slots=[]
    for j in range(len(layers)-1):
        for i in range(n):
            fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
            slots.append(ids[j] if ids else 0)
    fs.extend((tuple(reversed(range(n))),tuple(range((len(layers)-1)*n,len(layers)*n))))
    slots.extend((0,len(materials)-1))
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update()
    for ma in materials:m.materials.append(ma)
    for i,f in enumerate(m.polygons):f.material_index=slots[i]
    o=bpy.data.objects.new("Page hardware | "+name,m);collection.objects.link(o)
    return o


def section(side,u,v,angle,w,h,rad,z,shape="rect",drop=0):
    points=[]
    for x,y in rounded(w,h,min(w*.44,h*.40) if shape=="petal" else rad):
        if shape=="petal":
            x*=.74+.26*(y/(h/2)+1)/2
        dx=x*math.cos(angle)-y*math.sin(angle)
        dy=x*math.sin(angle)+y*math.cos(angle)
        points.append(at(side,u+dx,v+dy,z+drop*y/(h/2)))
    return points


def inscription(text,side,u,v,z,size,angle=0):
    curve=bpy.data.curves.new(text,"FONT");curve.font=font;curve.body=text
    curve.align_x="CENTER";curve.align_y="CENTER";curve.size=size;curve.resolution_u=3
    curve.materials.append(letter)
    o=bpy.data.objects.new("Printed key legend | "+text,curve);collection.objects.link(o)
    origin=at(side,u,v,z)
    a=math.radians(angle)
    X=(at(side,u+math.cos(a),v+math.sin(a),z)-origin).normalized()
    Y=(at(side,u-math.sin(a),v+math.cos(a),z)-origin).normalized()
    M=Matrix((X,Y,X.cross(Y).normalized())).transposed().to_4x4()
    M.translation=origin;o.matrix_world=M


def plate(side,w,h,offset=0):
    if side=="left":
        # Cut through the existing deck and fold the cartridge rim almost
        # flush. Only a narrow gasket and its radiused edge sit above the deck.
        worktop=bpy.data.objects["Console | uninterrupted top skin outside service recess"]
        cut=skin("deck cut tool",[section(side,offset,0,0,w-.4,h-.4,.77,z) for z in (-2,1.4)],[seal])
        mod=worktop.modifiers.new("recess for secondary-page keys","BOOLEAN")
        mod.operation="DIFFERENCE";mod.object=cut;mod.use_hole_tolerant=True
        bpy.context.view_layer.objects.active=worktop;bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut,do_unlink=True)
        return skin("flush key tray", [section(side,offset,0,0,ww,hh,.67,z) for ww,hh,z in
            ((w-.45,h-.45,-.48),(w,h,.45),(w-.20,h-.20,.64),(w-.59,h-.59,.58))],
            [seal,ring,coat],[0,1,2])
    layers=[]
    for ww,hh,r,z in ((w-.65,h-.45,.64,-.4),(w,h,1.05,.09),(w-.19,h-.19,.92,.45),
                      (w-.55,h-.48,.81,.63)):
        loop=section(side,offset,0,0,ww,hh,r,z)
        for vertex in loop:
            if style=="B":
                v=vertex.x-795.3
                mid=-41.5-.137*(vertex.x-772)
                side_offset=vertex.y-mid
                # Shaped shoulders merge into the narrow neck of the tongue.
                amount=min(1,max(0,(2.4-v)/5.9))
                vertex.y=mid+side_offset*(1-.22*amount)
                vertex.x-=1.4*max(0,abs(side_offset)/(w/2))**2
            if z<0:
                x=vertex.x
                carrier=104.6+(-.11*(x-793) if x<793 else -.29*(x-793))
                vertex.z=carrier-.18
                mid=-41.5-.137*(x-772)
                vertex.y=mid+.78*(vertex.y-mid)
        layers.append(loop)
    return skin(side+" folded bezel",layers,[coat,ring,coat],[0,1,0])


def key(side,u,v,angle,label,kind="square",active=False):
    wide,deep=((3.34,4.83) if kind=="petal" else (3.28,4.98) if kind=="piano" else (4.95,3.58))
    a=math.radians(angle)
    def sec(w,h,r,z,drop=0):return section(side,u,v,a,w,h,r,z,kind,drop)
    skin(label+" recessed boot",[sec(wide+.55,deep+.55,.58,.62),sec(wide+.60,deep+.60,.63,.70),
            sec(wide+.24,deep+.24,.54,.78),sec(wide,deep,.45,.68)],[seal,ring,seal],[0,1,0])
    ma=berth if label in ("泊位","货舱") else nav
    tilt=.40 if kind=="piano" else .08
    if kind=="piano":
        # An actual pivot under the paddle. The bank shares the same hinge
        # datum and a sculpted front toe; the nearby wheel remains independent.
        axis=at(side,u,v+deep*.43,1.44)
        tangent=(at(side,u+1,v,0)-at(side,u,v,0)).normalized()
        lateral=Vector((0,0,1)).cross(tangent)
        for sign in (-1,1):
            c=axis+tangent*sign*(wide*.44)
            rings=[[c+tangent*length+.29*(lateral*math.cos(t*math.tau/28)+
                    Vector((0,0,1))*math.sin(t*math.tau/28)) for t in range(28)]
                   for length in (-.24,.24)]
            skin("paddle hinge",rings,[ring])
    skin(label+" contoured plunger",[sec(wide-.18,deep-.18,.45,.70),sec(wide-.09,deep-.09,.46,1.08),
          sec(wide-.28,deep-.24,.47,1.34,tilt),sec(wide-.55,deep-.48,.41,1.39,tilt),
          sec(wide-.91,deep-.82,.34,1.32,tilt)],[seal,ma],[0,1,1,1])
    # Only one page is active in this docked capture. The lamp is a slim
    # light pipe underneath the leading edge and is separate from the key legend.
    du=math.sin(a)*(deep*.32);dv=-math.cos(a)*(deep*.32)
    optic=chosen if active else seal
    skin(label+" status pipe",[section(side,u+du,v+dv,a,1.07,.20,.09,1.31-tilt*.64),
             section(side,u+du,v+dv,a,1.07,.20,.09,1.43-tilt*.64)],[optic])
    inscription(label,side,u,v+.16,1.43,1.09 if kind=="piano" else 1.15,angle)


if style=="A":
    for side,labels in (("left",("航图","进近")),("right",("泊位","货舱"))):
        plate(side,13.7,6.2)
        for u,label in zip((-3.0,3.0),labels):key(side,u,0,0,label,active=label=="泊位")
elif style=="B":
    plate("right",18.6,9.35)
    # The two outer keys bear on the folded cheeks of the tongue. They
    # continue aft under the thumbwheel bezel and land on the old carrier.
    for sign in (-1,1):
        profiles=[]
        for v,inner,outer,bottom,top in ((-6.75,4.7,5.8,-.95,-.24),(-5.35,4.85,6.20,-1.22,-.10),
                          (-3.95,4.85,7.20,-1.75,.08),(-2.7,4.90,8.02,-2.12,.18),
                          (-1.6,4.95,8.63,-2.47,.26),(.8,5.12,8.84,-2.87,.22),
                          (2.8,5.25,8.17,-2.98,.08),(3.92,5.18,6.65,-2.70,-.10)):
            profiles.append([at("right",sign*u,v,z) for u,z in
                ((inner,bottom),(outer-.36,bottom+.37*(top-bottom)),(outer-.05,bottom+.54*(top-bottom)),(outer,top-.15),
                 (outer-.19,top+.07),(inner,top+.07))])
        skin("fan deck integral folded support",profiles,[coat,ring,coat],[0]*(len(profiles)-1))
    for u,v,a,tag in ((-6.32,-.36,24,"航图"),(-2.15,.78,8,"进近"),
                      (2.15,.78,-8,"泊位"),(6.32,-.36,-24,"货舱")):
        key("right",u,v,a,tag,"petal",tag=="泊位")
        if tag in ("航图","货舱"):
            angle=math.radians(a)
            for d in ((-.32,.32) if tag=="航图" else (0,)):
                x=u+d*math.cos(angle)-1.33*math.sin(angle)
                y=v+d*math.sin(angle)+1.33*math.cos(angle)
                skin(tag+" raised touch index",[section("right",x,y,angle,width,.21,.09,z)
                    for width,z in ((.35 if tag=="航图" else 1.22,1.37),(.28 if tag=="航图" else 1.14,1.55))],[berth if tag=="货舱" else nav])
elif style=="C":
    plate("left",18.82,7.2)
    for u,tag in zip((-6.2,-2.1,2.1,6.2),("航图","进近","泊位","货舱")):
        key("left",u,-.16 if tag in ("进近","泊位") else .38,0,tag,"piano",tag=="泊位")
else:raise ValueError(style)
bpy.context.view_layer.update()
collection["purpose"]="Optional physical page selectors; static concept at berth 01"
collection["scheme"]=style
bpy.context.scene["K01_button_study"]=style
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str((root/(style+".blend")).resolve()),compress=True)
