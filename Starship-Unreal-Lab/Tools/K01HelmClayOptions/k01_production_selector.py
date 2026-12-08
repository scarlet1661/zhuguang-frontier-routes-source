"""Serviceable K-01 berth hand control on the freight bridge master. Hull units in centimetres."""
import math

import bpy
from mathutils import Vector


def build():
    original = bpy.data.collections["K01 original | berth selector and structural tongue"]
    group = bpy.data.collections.new("K01 production | berth hand control")
    bpy.context.scene.collection.children.link(group)

    def finish(name, colour, metal, rough, grain=0, polished=False):
        mat = bpy.data.materials.new("K01 hand | " + name)
        mat.diffuse_color = (*colour, 1)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = mat.diffuse_color
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        position = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        shader.inputs["Specular IOR Level"].default_value = .29 if not metal else .42
        if grain:
            noise = nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = grain
            noise.inputs["Detail"].default_value = 1.3
            links.new(position, noise.inputs["Vector"])
            bumps = nodes.new("ShaderNodeBump")
            bumps.inputs["Distance"].default_value = .010 if not metal else .0035
            bumps.inputs["Strength"].default_value = .19
            links.new(noise.outputs["Fac"], bumps.inputs["Height"])
            links.new(bumps.outputs["Normal"], shader.inputs["Normal"])
            variation = nodes.new("ShaderNodeMapRange")
            variation.inputs["To Min"].default_value = rough - .065
            variation.inputs["To Max"].default_value = rough + .065
            links.new(noise.outputs["Fac"], variation.inputs["Value"])
            roughness = variation.outputs["Result"]
            if polished:
                touch=nodes.new("ShaderNodeAttribute")
                touch.attribute_name="contact"
                hue=nodes.new("ShaderNodeMixRGB")
                hue.inputs[2].default_value=(rough*.61,)*3 + (1,)
                links.new(touch.outputs["Fac"],hue.inputs[0])
                links.new(roughness,hue.inputs[1])
                roughness=hue.outputs[0]
            links.new(roughness, shader.inputs["Roughness"])
            if polished:
                # The mould surface has flattened irregular islands, with narrow
                # valleys between them. The mould texture also rolls over the edge.
                pebble=nodes.new("ShaderNodeTexVoronoi")
                pebble.feature='DISTANCE_TO_EDGE'
                pebble.inputs["Scale"].default_value=7.0 if name.startswith("moulded") else 10.0
                links.new(position,pebble.inputs['Vector'])
                grain_shape=nodes.new("ShaderNodeValToRGB")
                ramp=grain_shape.color_ramp;ramp.interpolation="EASE"
                ramp.elements[0].position=.008;ramp.elements[0].color=(.05,.05,.05,1)
                ramp.elements[1].position=.145;ramp.elements[1].color=(.83,.83,.83,1)
                links.new(pebble.outputs["Distance"],grain_shape.inputs[0])
                pebble_bump=nodes.new("ShaderNodeBump")
                pebble_bump.inputs["Strength"].default_value=.21
                pebble_bump.inputs["Distance"].default_value=.038 if name.startswith("moulded") else .015
                links.new(grain_shape.outputs[0],pebble_bump.inputs["Height"])
                links.new(bumps.outputs["Normal"],pebble_bump.inputs["Normal"])
                links.new(pebble_bump.outputs["Normal"],shader.inputs["Normal"])
                tone=nodes.new("ShaderNodeMixRGB")
                tone.inputs[1].default_value=(*(v*.82 for v in colour),1.)
                tone.inputs[2].default_value=(*(v*1.06 for v in colour),1.)
                links.new(grain_shape.outputs[0],tone.inputs[0])
                links.new(tone.outputs[0],shader.inputs["Base Color"])
        return mat

    rubber=finish("moulded graphite rubber",(.028,.034,.033),0,.65,9.8,True)
    plunger=finish("dyed key cap",(.073,.093,.097),0,.40,16,True)
    cast=finish("blue-grey conversion coating",(.122,.150,.146),.56,.40,11)
    seal=finish("compressed black lip",(.018,.022,.022),0,.61,16)
    dark=finish("grey hard carriage",(.060,.071,.070),.32,.42,13)
    shaft=finish("brushed journal and hub",(.27,.29,.274),.86,.30,32)
    index=finish("pigmented index insert",(.69,.445,.14),0,.47)
    inset=finish("oxidised captive recess",(.025,.033,.034),.56,.41)
    panel_finish=finish("fine-grain cabinet enamel",(.122,.148,.143),.38,.48,10)
    def deck(p):
        x,y,z=p
        return x,y-41.5-.137*(x-772),103.4+.117*(x-772)+z

    def surface(name, rings, mats, ids=None, world=False, closed=True, smooth=True, contact=None):
        n=len(rings[0])
        pts=[p for row in rings for p in row]
        faces=[]; slots=[]
        for j in range(len(rings)-1):
            for i in range(n):
                faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
                slots.append(ids[j] if ids else 0)
        if closed:
            faces+=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
            slots.extend((0,ids[-1] if ids else 0))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(pts if world else [deck(p) for p in pts],[],faces);mesh.update()
        for m in mats:mesh.materials.append(m)
        obj=bpy.data.objects.new("K01 hand | "+name,mesh);group.objects.link(obj)
        for i,(p,slot) in enumerate(zip(mesh.polygons,slots)):
            p.material_index=slot;p.use_smooth=smooth and i<(len(rings)-1)*n
        if contact:
            attr=mesh.attributes.new("contact","FLOAT","POINT")
            attr.data.foreach_set("value",[contact(*p) for p in pts])
        return obj

    def rounded(x,y,w,h,r,z):
        pts=[]
        for hx,hy,degrees in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
            for i in range(10):
                a=math.radians(degrees+90*i/9)
                pts.append((x+hx+r*math.cos(a),y+hy+r*math.sin(a),z))
        return pts
    def bezel(name,x,y,profile,mats,ids):
        return surface(name,[rounded(x,y,*r) for r in profile],mats,ids,closed=False)
    def gauss(x,y,rx,ry):
        return math.exp(-x*x/(rx*rx)-y*y/(ry*ry))

    replaced=("elastomer palm heel","soft ribbed thumbwheel","wheel index band","journal","accept key plunger",
              "concave accept cap","raised tactile bar","edge guard","countersunk captive retainer")
    for obj in original.objects:
        short=obj.name.removeprefix("K01 selector | ")
        if any(short==s or short.startswith(s+".") for s in replaced):
            obj.hide_render=True;obj.hide_set(True)
    panel=bpy.data.objects["K01 selector | removable instrument cover"]
    panel.material_slots[0].material=panel_finish

    # The heel sits on a keyed polymer shoe. Its contact surface is one crown carrying the
    # weight on either thenar eminence; the thumb side sweeps away from the wheel.
    palm_x=766.15
    def palm(row):
        scale,w,h,z,crown=row
        loop=[]
        for i in range(112):
            angle=i*math.tau/112;c=math.cos(angle);s=math.sin(angle)
            x=scale*w/2*math.copysign(abs(c)**.68,c)
            y=scale*h/2*math.copysign(abs(s)**.68,s)
            # The finger edge narrows toward the selector. A small offset accepts
            # the heel of the right hand without becoming a symmetric tablet.
            approach=max(0,min(1,(x-.2)/3.8))
            taper=1-.092*(x/(w/2)+.25)-.18*approach*approach*(3-2*approach)
            y*=taper
            x-=.21*scale*(s+.13)
            relief=(.47*gauss(x+1.1,y+2.7,3.2,2.5)+.67*gauss(x+.8,y-3.15,3.9,2.3)
                    -.41*gauss(x-.75,y-.42,2.8,2)+.077*x)
            loop.append((palm_x+x,y,z+crown*relief))
        return loop
    rows=[(1,11.30,12.65,.04,0),(1,11.45,12.85,.14,0),(1,11.45,12.85,.32,0),
          (.994,11.45,12.85,.435,0),(.995,11.13,12.60,.448,0)]
    surface("keyed wrist shoe",[palm(s) for s in rows],[dark,cast,seal],[0,0,1,2])
    rows=[(1,11.10,12.61,.40,0),(1,11.19,12.73,.53,.04),
          (1,11.26,12.83,.74,.12),(.994,11.26,12.83,.89,.20),
          (.972,11.26,12.83,1.10,.32),(.922,11.26,12.83,1.31,.52)]
    for i in range(22,0,-1):
        s=.90*i/22;rows.append((s,11.26,12.83,1.33+.62*(1-s*s),1-.47*s*s))
    rows.append((.0007,11.26,12.83,1.95,1))
    surface("tool-moulded palm saddle",[palm(row) for row in rows],[rubber],
            contact=lambda x,y,z:min(1,(.75*gauss(x-palm_x+.9,y-2.8,4,2.6)+
                                        .45*gauss(x-palm_x+.8,y+2.6,3.9,2.4))*min(1,max(0,z-.5))))

    # A thin face and a rolled-in black wall conceal the cut edges. Apertures
    # retain the existing pivot and switch centres.
    bezel("thumbwheel wiper aperture",778,2.25,[
        (8.23,5.18,.81,.55),(8.22,5.17,.80,.67),(8.06,5.02,.74,.75),
        (7.59,4.54,.65,.75),(7.45,4.41,.60,.66),(7.37,4.33,.59,.50),
        (7.35,4.30,.57,-.53)],[cast,dark,seal],[0,0,1,1,2,2])
    bezel("pushbutton rolling seal",783.8,-3.45,[
        (4.75,4.02,.79,.56),(4.73,4.00,.76,.70),(4.49,3.76,.66,.75),
        (4.25,3.57,.61,.70),(4.04,3.35,.58,.50),(3.86,3.14,.54,.50),
        (3.51,2.93,.50,.85),(3.21,2.61,.46,.84)],[cast,seal],[0,0,1,1,1,1,1])
    keyx,keyy=783.8,-3.45
    key=[]
    for row in [(3.18,2.57,.47,.58),(3.42,2.77,.50,.89),(3.43,2.79,.52,1.09),
                (3.38,2.74,.55,1.23),(3.24,2.60,.54,1.29)]:
        key.append(rounded(keyx,keyy,*row))
    for i in range(13,0,-1):
        t=i/14.; key.append(rounded(keyx,keyy,3.23*t,2.59*t,.54*t,1.045+.245*t*t))
    key.append(rounded(keyx,keyy,.005,.004,.001,1.045))
    surface("dished accept key",key,[plunger],
            contact=lambda x,y,z: min(1,gauss(x-keyx,y-keyy,1.22,1.)*max(0,(z-.6)*2)))
    # A shallow raised land can be felt at the far lip. Its inboard side remains
    # below the key rim; the centre of the dish stays clear for the fingertip.
    def disc(x,y,r,z):return [(x+r*math.cos(i*math.tau/40),y+r*math.sin(i*math.tau/40),z) for i in range(40)]
    surface("tactile lip on key",[rounded(keyx+.91,keyy,w,h,r,z) for w,h,r,z in
            ((.20,1.22,.09,1.105),(.19,1.19,.085,1.135),(.15,1.14,.065,1.167),(.07,.99,.03,1.186))],[plunger])

    # A smooth metal axle, a removable thumb barrel, end flanges and an
    # individual index mark fixed in one flute of the rotating overmould.
    def drum(name,stations,mats,ids=None,grip=False):
        rings=[];steps=240
        for y,r,cut in stations:
            loop=[]
            for i in range(steps):
                a=-math.tau*i/steps
                twist=.115*((y-2.2)/1.8)**2
                grooves=(.5+.5*math.cos(24*(a+twist)))**2
                radius=r-cut*grooves
                loop.append((778+radius*math.cos(a),y,-.38+radius*math.sin(a)))
            rings.append(loop)
        return surface(name,rings,mats,ids,contact=(lambda x,y,z:.62*gauss(x-778,y-2.1,1.5,1.7)*max(0,min(1,z/1.5))) if grip else None)
    drum("wheel journal",[(.02,.63,0),(4.45,.63,0)],[shaft])
    drum("barrel",[ (.34,1.83,0),(.38,2.03,0),(.49,2.10,0),(.56,2.22,0),(.63,2.30,.04),
                    (.79,2.50,.10),(1,2.63,.13),(1.31,2.69,.14),(1.73,2.73,.14),
                    (2.24,2.74,.14),(2.74,2.72,.14),(3.18,2.67,.14),(3.54,2.56,.13),
                    (3.76,2.43,.10),(3.92,2.23,.035),(4.01,2.11,0),(4.07,2.09,0),(4.11,1.82,0)],
         [shaft,dark,rubber],[0,0,1,1,2,2,2,2,2,2,2,2,2,2,1,0,0],True)
    markrings=[]
    for y,rad,wide in ((1.40,2.696,.0006),(1.47,2.707,.018),(1.62,2.720,.023),
                       (2.24,2.741,.023),(2.72,2.722,.023),(2.96,2.696,.023),(3.01,2.690,.0006)):
        a=math.radians(97.5)-.115*((y-2.2)/1.8)**2
        markrings.append([(778+(rad+off)*math.cos(a+side*wide),y,-.38+(rad+off)*math.sin(a+side*wide))
                          for side,off in ((-1,-.030),(-1,.004),(1,.004),(1,-.030))])
    surface("insert in selector flute",markrings,[index])

    # Rolled rails are pressed into the cover at both ends. The tangency to
    # the face follows each run, so there is no stacked rectangular end cap.
    for y in (-6.35,6.35):
        sections=[]
        for x,scale in ((775.8,.004),(776.1,.24),(776.5,.63),(777.1,.91),(777.7,1),
                        (786.6,1),(787.35,.87),(787.9,.58),(788.25,.27),(788.55,.004)):
            sections.append([(x,y+.40*scale*math.cos(i*math.tau/32),.592+.54*scale*math.sin(i*math.tau/32))
                             for i in range(32)])
        surface("pressed guard return",sections,[panel_finish])
    for x in (769.15,788.8):
        for y in (-5.6,5.6):
            # Existing cover holes: socketed heads and their captive washer share a single bore.
            rings=[disc(x,y,r,z) for r,z in ((.40,.59),(.40,.65),(.34,.685),(.25,.69),(.21,.71))]
            for r,z in ((.095,.711),(.088,.635),(.003,.632)):
                loop=[]
                for i in range(40):
                    ang=i*math.tau/40; rr=r*(1+.19*math.cos(5*ang))
                    loop.append((x+rr*math.cos(ang),y+rr*math.sin(ang),z))
                rings.append(loop)
            surface("captive flush drive",rings,[cast,shaft,inset],[0,0,1,1,1,2,2])

    # Visible lead-in shoe ahead of the existing structural socket. The
    # rubber wiper folds around the carrier and keys into the socket flange.
    sections=[]
    for xx,expand in ((838.54,0.),(838.73,.16),(838.94,.26),(839.22,.14),(839.65,.06)):
        t=(xx-835)/9;yy=-63-3*t;zz=82.4-2.9*t;w=6.9-.1*t
        outline=[(-w-.58,-1.48),(-w-.58,.04),(-w+.24,.95),(w-.24,.95),
                 (w+.58,.04),(w+.58,-1.48),(w+.15,-1.48),(w+.15,-.10),(w-.46,.52),
                 (-w+.46,.52),(-w-.15,-.10),(-w-.15,-1.48)]
        sections.append([(xx,yy+dy*(1+.012*expand),zz+dz+expand) for dy,dz in outline])
    surface("socket lead-in wiper",sections,[seal],world=True,smooth=False)
    def receiver(p):
        x,y,z=p;t=(x-835)/9
        return x,-63-3*t+y,82.4-2.9*t+z
    def receiver_plate(name,x,y,rows,mats,ids=None):
        return surface(name,[[receiver(p) for p in rounded(x,y,*row)] for row in rows],mats,ids,world=True)
    receiver_plate("tongue latch keeper",836.75,-.7,
                   [(2.28,4.42,.30,-.03),(2.20,4.34,.30,.18),(2.02,4.16,.29,.37)],[dark])
    # One spring latch crosses the joint and seats in the keeper on the tongue.
    # The release tip is curled upward enough for a gloved nail.
    slips=[]
    for x,w,z in [(835.84,2.16,.63),(835.98,2.30,.64),(836.20,2.41,.45),
                  (836.55,2.44,.31),(836.92,2.45,.35),(837.48,2.45,.67),
                  (838.24,2.50,1.38),(839.10,2.52,1.68),(840.75,2.53,1.63),(841.56,2.45,1.60)]:
        slips.append([receiver((x,y-.70,z+dz)) for y,dz in
                      ((-w/2,.02),(-w/2+.08,.10),(w/2-.08,.10),(w/2,.01),(w/2-.04,-.07),(-w/2+.04,-.07))])
    surface("resilient receiver latch",slips,[shaft],world=True,smooth=True)
    receiver_plate("latch root clamp",841.60,-.70,
                   [(1.54,3.23,.20,1.23),(1.49,3.19,.20,1.48),(1.30,3.03,.20,1.76),
                    (1.18,2.91,.18,1.80)],[cast])
    group["mount"]="Existing twin foot lands 844,-61,78 and 844,-71,78 cm"
    group["thumbwheelCentreCm"]=deck((778,2.25,-.38))
    group["acceptKeyXYLocal"]=[783.8,-3.45]
    return group
