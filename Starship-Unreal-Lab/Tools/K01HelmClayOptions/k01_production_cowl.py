"""Manufactured instrument binnacle for K-01. The ship coordinate unit is one centimetre."""
import math
from mathutils import Vector
import bpy


def build():
    group=bpy.data.collections.new("K01 pilot | demountable instrument binnacle")
    bpy.context.scene.collection.children.link(group)
    def mat(name,rgb,rough,metal=0,grain=0):
        m=bpy.data.materials.new("Binnacle | "+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
        tree=m.node_tree;p=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value=(*rgb,1);p.inputs["Metallic"].default_value=metal
        p.inputs["Roughness"].default_value=rough
        if grain:
            geom=tree.nodes.new("ShaderNodeNewGeometry")
            fine=tree.nodes.new("ShaderNodeTexNoise");fine.inputs["Scale"].default_value=grain
            fine.inputs["Detail"].default_value=2.2
            tree.links.new(geom.outputs["Position"],fine.inputs["Vector"])
            bump=tree.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.18
            bump.inputs["Distance"].default_value=.016
            tree.links.new(fine.outputs["Fac"],bump.inputs["Height"]);tree.links.new(bump.outputs["Normal"],p.inputs["Normal"])
            ramp=tree.nodes.new("ShaderNodeValToRGB")
            for stop,v in zip(ramp.color_ramp.elements,(rough-.115,min(.94,rough+.10))):
                stop.color=(v,v,v,1)
            tree.links.new(fine.outputs["Fac"],ramp.inputs[0]);tree.links.new(ramp.outputs["Color"],p.inputs["Roughness"])
        return m
    dash=mat("deep green-grey grained glare skin",(.054,.065,.061),.73,.04,10.5)
    dash_bsdf=next(n for n in dash.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    dash_bsdf.inputs["Specular IOR Level"].default_value=.24
    dash_bsdf.inputs["Sheen Weight"].default_value=.085
    ret=mat("black elastomer welt",(.021,.026,.024),.55,.01,23)
    graphite=mat("warm charcoal anodised aluminium",(.087,.098,.093),.40,.68,29)
    bright=mat("bead-blasted cut aluminium",(.32,.34,.326),.33,.81,43)
    vent_finish=mat("dark microporous hard anodise",(.032,.040,.043),.60,.51,18)
    enamel=mat("field-grey stoved enamel",(.186,.209,.197),.42,.41,19)
    dark=mat("recess velvet",(.009,.013,.013),.78)
    ink=mat("etched white infill",(.66,.69,.64),.55)
    # The shelf is a removable metal carrier with an impact-resistant top
    # strip. The curved flank castings retain their warmer painted finish.
    sill=bpy.data.objects["K01 selector | continuous cast instrument sill"]
    sill.data=sill.data.copy()
    sill.data.materials[0]=mat("extruded blue-black carrier",(.047,.065,.072),.48,.62,22)
    sill.data.materials.append(mat("milled graphite top wear strip",(.122,.143,.148),.37,.70,31))
    for f in sill.data.polygons:
        if f.index < len(sill.data.polygons)-2 and f.index%17 in (1,2,3):
            f.material_index=1
    def obj(name,verts,faces,materials,slots=None,smooth=False,edge=0):
        me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
        for m in materials:me.materials.append(m)
        for i,poly in enumerate(me.polygons):
            poly.material_index=(slots[i] if slots is not None else 0);poly.use_smooth=smooth
        o=bpy.data.objects.new("Binnacle | "+name,me);group.objects.link(o)
        if edge:
            mod=o.modifiers.new("tool radius","BEVEL");mod.width=edge;mod.segments=4
            mod=o.modifiers.new("machined face normals","WEIGHTED_NORMAL");mod.keep_sharp=True
        return o
    def loft(name,rings,mats,side=None,ends=True,smooth=False,edge=0):
        n=len(rings[0]);faces=[];mi=[]
        for j in range(len(rings)-1):
            for k in range(n):
                ix=j*n+k;nx=j*n+(k+1)%n
                faces.append((ix,nx,nx+n,ix+n));mi.append(side[j] if side else 0)
        if ends:
            faces.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]);mi+= [0,0]
        return obj(name,[pt for ring in rings for pt in ring],faces,mats,mi,smooth,edge)
    def smooth(a):
        a=max(0,min(1,a));return a*a*(3-2*a)
    def roof(y,t):
        ay=abs(y);bend=smooth((y+54.)/24.)
        fx=(869.2+.268*(y+62.0))*(1-bend)+872.5*bend
        fz=128.35*(1-bend)+140.85*bend
        bx=888.-7*max(0,min(1,(ay-66)/27))
        bz=146.12-5.5*max(0,min(1,(ay-66)/27))
        # The lip overhangs the instrument flanges to catch oblique light.
        # Its radius rolls away progressively at each end, leaving the returns visible.
        fx-=7.0-2.8*smooth((ay-69)/16)
        # Clearance to the complete live top row of the lower berth display.
        # The relief blends out over the rising saddle between the screens.
        fx+=2.85+.38*(1-smooth((y+39)/8.))
        crest=.62*math.sin(math.pi*t)*(1-.22*(ay/90)**2)
        return Vector((fx*(1-t)+bx*t,y,fz*(1-t)+bz*t+crest))
    old=bpy.data.objects["K01 selector | serviceable cowl between sill and instruments"]
    old.hide_set(True);old.hide_render=True
    # The earlier anti-glare sill was an almost white, grazing reflector at
    # the pilot eye. Keep the air outlets and window rebate in their exact
    # places and put a lower-sheen material on this cockpit-side part only.
    cockpit_sill=bpy.data.objects["Sill | developed anti-glare surface"]
    flock=mat("charcoal short-pile glare shelf",(.024,.031,.030),.89,0,13.6)
    fp=next(n for n in flock.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    fp.inputs["Specular IOR Level"].default_value=.17;fp.inputs["Sheen Weight"].default_value=.09
    cockpit_sill.data=cockpit_sill.data.copy()
    cockpit_sill.data.materials[0]=flock
    def off(y,t,h):
        return roof(y,t)+Vector((0,0,h))
    # The vent is a removable formed cassette over an actual hole. Bounding
    # the hole with rows of the shell avoids coincident dark overlays.
    gap_left,gap_right=-83.,-47.
    parting=-38.50
    for name,start,end in (("berth top casting",-86.3,parting-.11),("flight top casting",parting+.11,80.55)):
        ys=sorted({start,end,*[y for y in range(-86,82,2) if start<y<end],
                   *[y for y in (gap_left,gap_right) if start<y<end]})
        ts=(0.,.045,.12,.20,.27,.32,.48,.64,.74,.80,.87,.94,1.)
        vs=[];fs=[];slots=[];index={}
        def quad(pts,k):
            face=[]
            for p in pts:
                key=tuple(round(x,5) for x in p)
                if key not in index:
                    index[key]=len(vs);vs.append(p)
                face.append(index[key])
            fs.append(tuple(face));slots.append(k)
        for i,(lo,hi) in enumerate(zip(ys,ys[1:])):
            for j,(a,b) in enumerate(zip(ts,ts[1:])):
                if gap_left<=lo and hi<=gap_right and .20<=a and b<=.87:continue
                q=[roof(lo,a),roof(lo,b),roof(hi,b),roof(hi,a)]
                quad(q,0)
                for e,wall in enumerate((i==0 or lo==gap_right and a>=.20 and b<=.87,
                                    b==.20 and gap_left<=lo and hi<=gap_right,
                                    hi==gap_left and a>=.20 and b<=.87 or i==len(ys)-2,
                                    a==0 or a==.87 and gap_left<=lo and hi<=gap_right)):
                    if wall:
                        p,r=q[e],q[(e+1)%4];quad([p,r,r-Vector((0,0,1.4)),p-Vector((0,0,1.4))],1)
        o=obj(name,vs,fs,[dash,graphite],slots)
        for f in o.data.polygons:f.use_smooth=(f.material_index==0)
        sections=[]
        for y in ys:
            p=roof(y,0)
            profile=[(.99,.11),(.35,.25),(-.08,.225),(-.43,.11),(-.68,-.10),(-.84,-.39),
                     (-.90,-.72),(-.83,-1.03),(-.61,-1.29),(-.28,-1.46),(.20,-1.50),
                     (.63,-1.42),(.83,-1.25),(.67,-.84),(1.32,-.68)]
            width=1.35-.18*smooth((abs(y)-71)/14.)
            sections.append([p+Vector((dx*1.36,0,dz*width)) for dx,dz in profile])
        o=loft(name+" rolled impact edge",sections,[ret],smooth=True)
        for f in list(o.data.polygons)[-2:]:f.use_smooth=False
    loft("replaceable stepped compression seal",[[off(y,t,h) for y,h in
         [(parting-.28,-.18),(parting+.28,-.18),(parting+.28,-.72),(parting-.28,-.72)]]
         for t in (0,.1,.2,.35,.5,.65,.8,1.)],[ret])

    # Make the insert in physical surface coordinates. Its section includes a
    # compressed seal, a rolled perimeter and the front face of the drawn flange.
    cy=(gap_left+gap_right)/2
    def deck(u,v,h):
        return off(cy+u,.535+v/30.,h)
    def rr(cx,cy,w,h,r,steps=10):
        return [(cx+x+r*math.cos(math.radians(a+90*i/(steps-1))),
                 cy+y+r*math.sin(math.radians(a+90*i/(steps-1))))
                for x,y,a in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)) for i in range(steps)]
    def deckring(w,h,r,z):return [deck(u,v,z) for u,v in rr(0,0,w,h,r)]
    loft("removable outlet turned surround",[deckring(w,h,r,z) for w,h,r,z in
         [(38.2,22.65,1.12,-.05),(38.2,22.65,1.12,.10),(37.8,22.20,.99,.20),(37.0,21.4,.85,.30),
          (33.8,17.7,.72,.29),(33.25,17.20,.58,.17),(32.84,16.79,.53,-.20),(32.7,16.64,.50,-1.20)]],
         [ret,vent_finish,graphite],[0,0,1,1,1,2,1],ends=False)
    # Keep the true open throat. Only the bottom closes this folded well.
    loft("outlet plenum internal well",[deckring(35.6,19.8,.65,-1.05),deckring(34.3,19.0,.55,-4.50)],
         [dark],ends=False)
    bottom=deckring(34.3,19.0,.55,-4.50)
    obj("outlet plenum back",bottom,[tuple(range(len(bottom)))],[dark])
    for u in (-8.15,8.15):
        for v in (-6.55,-3.3,0,3.3,6.55):
            sections=[]
            for dx,lift in [(-7.73,-.20),(-7.38,-.02),(-6.72,0),(6.72,0),(7.38,-.02),(7.73,-.20)]:
                prof=[(-.97,-.76),(-.87,-.46),(-.67,-.37),(-.44,-.40),(1.26,-1.55),
                      (1.26,-1.90),(.97,-1.86),(-.66,-.78)]
                sections.append([deck(u+dx,v+dv,z+lift) for dv,z in prof])
            o=loft("return-air rolled vane",sections,[vent_finish,graphite],edge=.04)
            for f in o.data.polygons:
                if f.index%8==1:f.material_index=1
    loft("centre anti-rattle comb",[deckring(.89,17.63,.35,-1.48),deckring(.89,17.63,.35,.10)], [graphite],edge=.10)

    def headed(name,point,axis,r,base,alloy):
        n=Vector(axis).normalized();a=n.cross(Vector((0,1,0))).normalized();b=n.cross(a)
        def ring(rad,z,lobes=0):
            return [point+n*z+(a*math.cos(t)+b*math.sin(t))*(rad*(1+lobes*math.cos(6*t))) for t in [i*math.tau/48 for i in range(48)]]
        return loft(name,[ring(r*1.27,-.04),ring(r*1.27,.07),ring(r*1.02,.09),ring(r*.94,.14),
                    ring(r*.70,.21),ring(r*.43,.145,.19),ring(r*.37,-.04,.16),ring(r*.02,-.05)],
                    [base,alloy,dark],[0,0,1,1,1,2,2],ends=False)
    for u in (-17.72,17.72):
        for v in (-9.23,9.23):
            p=deck(u,v,.24);normal=(deck(u,v+.01,.24)-p).cross(deck(u+.01,v,.24)-p).normalized()
            headed("captive vent retainer",p,normal,.51,ret,bright)
    # The anti-glare moulding is vulcanised around a thin metal backbone.
    # At each end it bends down around the cheek and a real pressure shoe
    # catches the return. A cut cross-section formerly faced the pilot.
    for sign,end,cheek in ((1,80.55,(866.4,82.4,137.8)),(-1,-86.3,(858.1,-89.1,126.8))):
        p=roof(end,0);q=Vector(cheek)
        stations=[(p,1.0),(p+Vector((.08,sign*.72,-.04)),1.0),
                 (p+Vector((.19,sign*1.37,-.28)),.96),
                 (p+Vector((.49,sign*1.86,-.83)),.94),
                 (q+Vector((-.12,sign*.19,.15)),.84),(q+Vector((.66,0,-1.55)),.65)]
        rings=[]
        for i,(v,scale) in enumerate(stations):
            slope=(stations[min(i+1,len(stations)-1)][0]-stations[max(0,i-1)][0]).normalized()
            vertical=Vector((1,0,0)).cross(slope).normalized()*sign
            rings.append([v+Vector((dx*1.36,0,0))+vertical*(dz*scale*1.17) for dx,dz in profile])
        loft("moulded brow end return",rings,[ret],smooth=True)
        # Saddle foot follows the sloping cast cheek. The visible screw is
        # a service fastener with a counterseat and a recessed six-lobe drive.
        pp=q+Vector((.79,0,-1.30))
        prs=[(-1.47,-.85),(-.70,-1.48),(2.8,-1.22),(3.1,-.5),(3.1,3.75),
             (2.40,4.3),(-.62,4.3),(-1.47,3.20)]
        rrings=[[pp+Vector((dx,sign*dy,z)) for dx,dy in prs] for z in (-.68,.16)]
        loft("brow pressure shoe",rrings,[graphite],edge=.18)
        headed("brow shoe shoulder screw",pp+Vector((1.10,sign*2.67,.16)),(0,0,1),.52,graphite,bright)
        # A bent forward ear fixes the rubber-backed end to the front of
        # each cheek. Its screw can be withdrawn from the pilot's side.
        # Both folded legs straddle the same casting, with a recessed seal.
        y0=79.70 if sign==1 else -87.67
        z0=139.6 if sign==1 else 128.68
        x0=866.00 if sign==1 else 857.75
        def clamp_ring(h,scale):
            return [Vector((x0+dx*scale,y0+sign*dy*scale,z0+h)) for dx,dy in
                    [(-1.10,-.60),(-.86,-.82),(.63,-.82),(1.22,-.40),
                     (1.66,2.70),(1.57,3.12),(.91,3.18),(-.23,2.96)]]
        loft("rubber cheek seal beneath clamp",[clamp_ring(-4.3,1.07),clamp_ring(-.62,1.07)],[ret],edge=.08)
        loft("forward brow clamping ear",[clamp_ring(-4.12,.87),clamp_ring(-3.76,.98),
                   clamp_ring(-.78,.98),clamp_ring(.05,.94)],[graphite],edge=.16)
        headed("recess in forward ear",Vector((x0-.78,y0+sign*.59,z0-2.72)),
               (-.981,sign*.190,.026),.52,graphite,bright)

    # A field-replaceable supply / display drawer fastens to the existing sill.
    # Status lenses and a recessed pull have their own openings in the face.
    origin=Vector((851.8,21.,77.25));right=Vector((0,-1,0));up=Vector((.19,0,.982)).normalized()
    normal=right.cross(up).normalized()
    def point(u,v,h):return origin+right*u+up*v+normal*h
    def plate(cx,cy,w,h,r,z):return [point(u,v,z) for u,v in rr(cx,cy,w,h,r)]
    for ob in bpy.context.scene.objects:
        if ob.name.startswith(tuple("K01 selector | "+s for s in ("removable avionics access seal","avionics access face",
                         "keeper finger relief","captive lever body","keeper pivot","raceway ID"))):
            ob.hide_render=True;ob.hide_set(True)
    profiles=[(76.6,8.1,1.2,-4.0),(76.6,8.1,1.2,-.8),(76.4,7.98,1.12,-.48),
              (75.90,7.52,.93,-.44),(75.60,7.31,.85,-.07),(74.95,6.77,.69,.18)]
    face=loft("lower line-replaceable power drawer",[plate(0,0,*row) for row in profiles],
              [graphite,ret,enamel],[0,0,1,1,2])
    face.data.polygons[-1].material_index=2
    def cutwindow(name,u,v,w,h,r):
        cutter=loft("cutting tool",[plate(u,v,w,h,r,-4.8),plate(u,v,w,h,r,2)], [dark])
        tool=face.modifiers.new(name,"BOOLEAN");tool.operation="DIFFERENCE";tool.object=cutter
        bpy.context.view_layer.objects.active=face;bpy.ops.object.modifier_apply(modifier=tool.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
    def sunken(name,x,y,w,h,r):
        return loft(name,[plate(x,y,w+.5,h+.5,r+.1,.23),plate(x,y,w+.18,h+.18,r+.08,.38),
                         plate(x,y,w-.16,h-.16,r,.25),plate(x,y,w-.6,h-.6,max(.2,r-.22),-.92)],
                    [graphite,bright],[0,1,0],ends=False)
    label_font=bpy.data.fonts.load("C:/Windows/Fonts/consola.ttf",check_existing=True)
    from mathutils import Matrix
    def textmark(label,u,v,size,material=ink,z=.25):
        c=bpy.data.curves.new(label,"FONT");c.font=label_font;c.body=label;c.size=size;c.resolution_u=5
        c.align_x="CENTER";c.align_y="CENTER";c.materials.append(material)
        o=bpy.data.objects.new("Binnacle | "+label,c);group.objects.link(o)
        o.location=point(u,v,z);o.rotation_euler=Matrix((right,up,normal)).transposed().to_euler()
    for u in (-32.9,32.9):
        cutwindow("recess for quarter-turn pull",u,0,5.8,3.78,.68)
        sunken("cast latch socket",u,0,5.8,3.78,.68)
        loft("latch socket floor",[plate(u,0,5.55,3.52,.57,-1.06),plate(u,0,5.55,3.52,.57,-.96)], [dark])
        loft("folding cam paddle",[plate(u,.04,4.62,1.71,.40,-.79),plate(u,.04,4.62,1.71,.40,-.20),
                                  plate(u,.04,4.39,1.51,.36,-.04)], [graphite,bright],[0,1])
        headed("paddle pivot",point(u+1.34,.04,-.08),normal,.30,graphite,bright)
    for u in (-20.3,-10.5):
        cutwindow("status optic aperture",u,.10,7.25,2.28,.48);sunken("status optic bezel",u,.10,7.25,2.28,.48)
        on=u<-15
        col=(.119,.255,.174) if on else (.105,.113,.098)
        lm=mat("shore status lens" if on else "battery status lens",col,.24,.04)
        p=next(n for n in lm.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Coat Weight"].default_value=.4
        if on:
            p.inputs["Emission Color"].default_value=(.25,.57,.35,1)
            fc=p.inputs["Emission Strength"].driver_add("default_value").driver
            var=fc.variables.new();var.name="on";var.targets[0].id_type='SCENE';var.targets[0].id=bpy.context.scene
            var.targets[0].data_path='["ground_power"]';fc.expression=".65*on"
        loft("legend light optic",[plate(u,.10,6.87,1.89,.36,-.51),plate(u,.10,6.69,1.74,.34,-.30)], [lm])
        textmark("EXT" if on else "BAT",u,.10,1.55,ink,-.28)
    textmark("K-01   /   DISPLAY POWER",9.4,.18,1.26)
    for u in (-27.1,27.1):
        headed("recessed cover anchor",point(u,0,.2),normal,.58,enamel,bright)
    bpy.context.view_layer.update()
    return group
