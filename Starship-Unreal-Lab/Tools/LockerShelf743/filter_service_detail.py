"""K-01 flat filter service drawer, isolated articulated art model. Dimensions in cm."""
from pathlib import Path
from math import cos, sin, pi, radians
import json
import sys
import bpy
from mathutils import Vector, Matrix

LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB/'Automation'/'Evidence'
OUT = EVIDENCE/'K01LockerShelfStudy'/'concepts'/'filter-service-options'/'A-service-detail-p1'
OUT.mkdir(parents=True,exist_ok=True)
INNER, SLEEVE, SLOT = 4.0, 4.2, 4.5
FRONT = -13.0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene = bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01

def finish(name, rgb, metallic, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color=(*rgb,1)
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb, 1)
    bs.inputs['Metallic'].default_value = metallic
    bs.inputs['Roughness'].default_value = rough
    return m

panel = finish('Graphite painted sheet', (.074,.090,.099), .46,.35)
alloy = finish('Machined aluminium', (.43,.47,.48), .82,.29)
dark = finish('Gunmetal tray', (.047,.060,.069), .56,.38)
steel = finish('Satin nickel', (.36,.37,.34), .77,.32)
rubber = finish('Rubber bearing pads', (.026,.033,.033), .04,.62)
gasket = finish('Filter seal', (.022,.076,.072), .09,.51)
glass = finish('Display glass', (.018,.034,.043), .25,.20)
media = finish('Folded filter medium', (.51,.485,.38), .12,.57)
shell = finish('Grey locker', (.25,.27,.265), .4,.48)
ground = finish('Work surface', (.055,.066,.07), .14,.62)
oxide = finish('Manganese phosphate', (.048,.056,.061), .66,.36)
thumb = finish('Ochre thumb tab', (.32,.165,.050), .46,.39)
copper = finish('Screen flex copper', (.29,.125,.045), .65,.32)
sight = finish('Sealed sight glass', (.78,.89,.90), .01,.065)
# Thin coated windows use surface Fresnel, leaving the real pleat geometry legible.
tree=sight.node_tree
spec=tree.nodes.new('ShaderNodeBsdfGlossy')
spec.inputs['Roughness'].default_value=.065
clear=tree.nodes.new('ShaderNodeBsdfTransparent')
clear.inputs[0].default_value=(.974,.992,.995,1)
fresnel=tree.nodes.new('ShaderNodeFresnel')
fresnel.inputs['IOR'].default_value=1.42
mix=tree.nodes.new('ShaderNodeMixShader')
for src,dst in ((fresnel.outputs[0],mix.inputs[0]),(clear.outputs[0],mix.inputs[1]),
                (spec.outputs[0],mix.inputs[2]),(mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])):
    tree.links.new(src,dst)
steel.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value=.47
for coating in (panel,dark,oxide):
    nodes=coating.node_tree.nodes
    grain=nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=180
    grain.inputs['Detail'].default_value=1
    variation=nodes.new('ShaderNodeMapRange')
    r=nodes['Principled BSDF'].inputs['Roughness'].default_value
    variation.inputs['To Min'].default_value=r-.035
    variation.inputs['To Max'].default_value=r+.035
    coating.node_tree.links.new(grain.outputs['Fac'],variation.inputs[0])
    coating.node_tree.links.new(variation.outputs[0],nodes['Principled BSDF'].inputs['Roughness'])

def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(mat)
    return obj

def prism(name, outline, lo, hi, mat):
    if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(outline,outline[1:]+outline[:1]))<0:
        outline=list(reversed(outline))
    n = len(outline)
    verts = [(x,y,h) for h in (lo,hi) for x,y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name, verts, faces, mat)

def round_rect(x0,x1,y0,y1,r):
    points = []
    for x,y,a0 in [(x1-r,y0+r,-pi/2),(x1-r,y1-r,0),(x0+r,y1-r,pi/2),(x0+r,y0+r,pi)]:
        points.extend((x+r*cos(a0+pi*i/16),y+r*sin(a0+pi*i/16)) for i in range(9))
    return points

def rect(name, x0,x1,y0,y1,z0,z1,mat,r=.12):
    return prism(name,round_rect(x0,x1,y0,y1,r),z0,z1,mat)

def circle(r,n=96):
    return [(r*cos(2*pi*i/n),r*sin(2*pi*i/n)) for i in range(n)]

def cylinder(name,x,y,r,z0,z1,mat):
    return prism(name,[(x+a,y+b) for a,b in circle(r)],z0,z1,mat)

def target(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def subtract(obj, tool):
    target(obj)
    mod = obj.modifiers.new('Open the metal', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = tool
    if obj.modifiers[0] != mod:
        bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)

def bevel(obj, size):
    mod = obj.modifiers.new('Finished edges','BEVEL')
    mod.width = size
    mod.segments = 3
    mod.limit_method = 'ANGLE'
    obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj

def turned(name,x,y,profile,mat,n=64):
    verts=[(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n),z) for r,z in profile for i in range(n)]
    faces=[]
    for h in range(len(profile)):
        k=(h+1)%len(profile)
        for i in range(n):
            j=(i+1)%n
            faces.append((h*n+i,h*n+j,k*n+j,k*n+i))
    return mesh(name,verts,faces,mat)

def annulus(name,x,y,outer,inner,bottom,top,mat):
    return turned(name,x,y,[(outer,bottom),(outer,top),(inner,top),(inner,bottom)],mat)

def hex_screw(name,x,y,r,z,mat=steel):
    head=cylinder(name,x,y,r,z-.09,z+.035,mat)
    key=[(x+.46*r*cos(i*pi/3),y+.46*r*sin(i*pi/3)) for i in range(6)]
    subtract(head,prism('Driver pocket',key,z-.05,z+.18,mat))
    return bevel(head,.016)

def yz_extrusion(name, side, left, right, mat):
    ob=prism(name,side,left,right,mat)
    ob.data.transform(Matrix(((0,0,1,0),(1,0,0,0),(0,1,0,0),(0,0,0,1))))
    return ob

def axle(name,y,z,r,x0,x1,mat):
    return yz_extrusion(name,[(y+a,z+b) for a,b in circle(r,40)],x0,x1,mat)

def slot_path(r):
    lead=[(-r-.45,FRONT),(-r-.17,FRONT+.43),(-r,FRONT+1.25)]
    return lead+[(r*cos(pi-pi*i/72),r*sin(pi-pi*i/72)) for i in range(73)]+[(-x,y) for x,y in reversed(lead)]

def sensor_footprint(inset):
    x0,x1=6.34+inset,10.14-inset
    y0,y1=1.48+inset,6.72-inset
    return [(x0,y0),(x1,y0),(x1,y1-.72),(x1-.72,y1),(x0,y1)]

fixed = prism('Receiver sheet, open towards the player',
              [(-32,FRONT),*slot_path(SLOT),(12,FRONT),(12,16),(-32,16)],0,.32,panel)
subtract(fixed,rect('Filter aperture',-28.8,-6.6,-9.0,9.0,-1,1,panel,.9))
subtract(fixed,prism('Keyed through-hole for the outboard module',sensor_footprint(0),-1,1,panel))
bevel(fixed,.055)
cheek = prism('Folded sides of receiver',slot_path(SLOT)+slot_path(SLOT+.32)[::-1],-2.42,.07,dark)
bevel(cheek,.045)
lip=prism('Exposed folded lead-in lip',slot_path(SLOT+.012)+slot_path(SLOT+.24)[::-1],.306,.402,steel)
bevel(lip,.024)
catch = bevel(rect('Catch pan below the actual hole',-31.0,11.8,-13.4,15.5,-3.05,-2.75,dark,.6),.09)
subtract(catch,rect('Relief for two fixed wet galleries',-29.7,-7.1,-2.45,14.1,-3.5,-2.4,dark,.6))
bevel(rect('Wet manifold lower shell',-30.6,-6.9,-7.9,14.5,-4.75,-4.39,dark,.55),.11)
bevel(rect('Rear chassis seam',-31.5,11.9,14.8,15.4,-2.8,1.05,panel),.12)
sensor = bevel(prism('Inset pressure sensor body',sensor_footprint(.085),-1.10,.49,dark),.06)
bevel(prism('Sensor bearing flange',sensor_footprint(-.4),.32,.54,steel),.06)
bevel(prism('Dry module cover seal',sensor_footprint(.125),.54,.65,rubber),.045)
cover=prism('Sensor cover',sensor_footprint(.16),.65,1.12,panel)
for x,high in [(8.82,True),(7.44,False)]:
    subtract(cover,rect('Etched pressure symbol',x-.22,x+.22,5.57,5.641,1.074,1.20,panel,.024))
    if high:
        subtract(cover,rect('Positive pressure leg',x-.036,x+.036,5.395,5.82,1.074,1.20,panel,.022))
bevel(cover,.06)
for x,y in ((6.95,2.18),(9.31,5.82)):
    hex_screw('Sealed cover screw',x,y,.205,1.13)
for x,y in [(6.31,1.45),(9.45,6.61)]:
    hex_screw('Captive sensor fixing',x,y,.20,.56)

def tube(name,points,r,mat):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=r
    curve.bevel_resolution=3
    curve.use_fill_caps=True
    pts=[Vector(p) for p in points]
    fillet=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        trim=min((a-b).length*.42,(c-b).length*.42,r*3.4)
        u=b+(a-b).normalized()*trim
        v=b+(c-b).normalized()*trim
        for j in range(6):
            t=j/5
            fillet.append((1-t)**2*u+2*t*(1-t)*b+t*t*v)
    fillet.append(pts[-1])
    spline=curve.splines.new('POLY')
    spline.points.add(len(fillet)-1)
    for p,co in zip(spline.points,fillet):
        p.co=(*co,1)
    obj=bpy.data.objects.new(name,curve)
    scene.collection.objects.link(obj)
    curve.materials.append(mat)
    return obj

basin=rect('Fixed wet manifold face',-28.7,-6.7,-8.9,8.9,-2.72,-2.40,panel,.9)
for i,x in enumerate((-25.2,-10.4)):
    subtract(basin,cylinder('Gallery through-hole',x,.3,.81,-3,-2,panel))
    cap=prism('Wet gallery inspection flange',[(x-1.37,-.78),(x-.81,-1.29),(x+.77,-1.29),(x+1.38,-.78),
        (x+1.43,1.22),(x+.86,3.69),(x+.51,4.06),(x-.51,4.06),(x-.86,3.69),(x-1.43,1.22)],
        -2.41,-2.26,alloy)
    subtract(cap,cylinder('Through port in inspection flange',x,.3,1.05,-2.8,-2,steel))
    arrow=[(-.085,-.48),(.085,-.48),(.085,.06),(.25,.06),(0,.50),(-.25,.06),(-.085,.06)]
    direction=-1 if i==0 else 1
    subtract(cap,prism('Flow direction engraving',[(x+a,2.10+direction*b) for a,b in arrow],-2.32,-2.16,alloy))
    bevel(cap,.045)
    for a in (-.60,.60):
        hex_screw('Gallery flange screw',x+a,3.37,.19,-2.25)
    turned('Dry-break socket',x,.3,[(1.36,-2.42),(1.36,-2.30),(1.14,-2.24),(1.05,-2.03),
           (.90,-1.96),(.81,-2.05),(.81,-2.70),(1.13,-2.70)],steel)
    annulus('Socket sealing ring',x,.3,.88,.78,-2.15,-2.10,rubber)
    bevel(cylinder('Recessed valve face',x,.3,.635,-2.69,-2.44,oxide),.06)
    annulus('Poppet bead',x,.3,.52,.47,-2.46,-2.425,steel)
    # Each pressure line starts at its own liquid port and stays on the fixed chassis.
    y=12.75-i*1.35
    tube('Subplate liquid gallery',[(x,.3,-2.55),(x,.3,-3.35),(x,.59,-3.62),
         (x,y-.5,-3.62),(x,y,-3.25),(x,y,.57)],.34,dark)
    subtract(fixed,cylinder('Fixed riser penetration',x,y,.40,-.4,.6,steel))
    bevel(annulus('Bulkhead collar',x,y,.75,.34,.28,.59,alloy),.045)
    hexagon=[(x+.55*cos(a*pi/3),y+.55*sin(a*pi/3)) for a in range(6)]
    bevel(prism('Union nut',hexagon,.54,1.12,steel),.045)
    sx=8.82-i*1.38
    tube('Pre-filter pressure' if i==0 else 'Post-filter pressure',
         [(x,y,.86),(x+.76,y,.86),(sx-.75,y,.86),(sx-.29,y-.13,.86),
          (sx-.08,y-.38,.86),(sx,y-.75,.86),(sx,6.42,.86)],.108,alloy)
    for clamp_x in (-3.8,3.4):
        bevel(rect('Saddle over pressure line',clamp_x-.24,clamp_x+.24,y-.27,y+.27,.32,.998,oxide),.08)
    union=prism('Hexagonal pressure line ferrule',circle(.30,6),6.41,7.18,steel)
    union.data.transform(Matrix.Translation((sx,0,.86)) @ Matrix.Rotation(-pi/2,4,'X'))
    bevel(union,.036)
bevel(basin,.045)

def group(name):
    obj=bpy.data.objects.new(name,None)
    scene.collection.objects.link(obj)
    return obj

drawer=group('Sliding display and storage saddle')
filter_element=group('Removable flat filter cassette')
def attach(obj, parent):
    obj.parent = parent
    return obj

def on_drawer(obj):
    return attach(obj,drawer)

def on_filter(obj):
    return attach(obj,filter_element)

def bore(name,z0,z1):
    return cylinder(name,0,0,INNER,z0,z1,alloy)

carrier=on_drawer(rect('Sliding screen carrier',-32.2,11.7,-12.3,12.8,1.68,2.25,panel,.8))
subtract(carrier,bore('Carrier bore',1,3))
subtract(carrier,rect('Drawer pull scallop',-24.72,-16.70,-12.95,-11.20,1.1,2.6,panel,.50))
bevel(carrier,.11)
on_drawer(bevel(rect('Display bonded gasket',-30.85,-10.45,-10.93,11.05,2.22,2.285,oxide,.86),.035))
on_drawer(bevel(rect('Flush display',-30.7,-10.6,-10.8,10.9,2.28,2.34,glass,.72),.035))
for x,y in ((-31.19,11.62),(10.49,-10.73)):
    on_drawer(hex_screw('Recessed carrier fixing',x,y,.30,2.255))
sleeve=on_drawer(cylinder('Hollow locating sleeve',0,0,SLEEVE,-1.5,1.82,alloy))
subtract(sleeve,bore('Sleeve bore',-2,3))
bevel(sleeve,.055)

with bpy.data.libraries.load(str(EVIDENCE/'PumpCore738r3'/'C02-service.blend'),link=False) as (avail, assets):
    assets.objects=['SM_K01_C02_Saddle']
saddle=assets.objects[0]
scene.collection.objects.link(saddle)
saddle.data.transform(Matrix.Scale(100.0,4))
saddle.location=(0,0,2.25)
saddle.rotation_euler=(0,0,pi)
color_slots={'mat_0252':alloy,'mat_0253':panel,'mat_0000':rubber,'mat_0004':dark,'mat_0254':steel}
for i,slot in enumerate(saddle.data.materials):
    if slot.name in color_slots: saddle.data.materials[i]=color_slots[slot.name]
on_drawer(saddle)
subtract(saddle,bore('Open only the centre of the saddle',1.5,4.0))
bevel(saddle,.025)

outline=round_rect(-28.52,-6.88,-8.70,8.70,1.0)
body=on_filter(prism('Deep drawn filter pan',outline,-1.84,-.06,dark))
subtract(body,rect('Wet chamber',-28.06,-7.34,-8.26,8.26,-1.53,.4,dark,.65))
for x in (-25.2,-10.4):
    subtract(body,cylinder('Transfer bore',x,.3,.50,-2,-1.40,steel))
guide_x,guide_y=-26.55,6.35
subtract(body,cylinder('Locating pin pocket',guide_x,guide_y,.29,-2,-1.40,steel))
bevel(body,.065)
for x in (-25.2,-10.4):
    spigot=on_filter(cylinder('Cartridge port nose',x,.3,.74,-2.20,-1.82,steel))
    subtract(spigot,cylinder('Cartridge line bore',x,.3,.5,-2.35,-1.76,steel))
    bevel(spigot,.03)
seal=on_filter(prism('Lift-out seal',outline,-.06,.08,gasket))
subtract(seal,rect('Inside the perimeter gasket',-28.15,-7.25,-8.34,8.34,-.4,.4,gasket,.7))
bevel(seal,.035)
lid=on_filter(rect('Service lid',-28.36,-7.04,-8.54,8.54,.08,.42,panel,.84))
cut_corner=[(-9.63,8.92),(-6.35,5.64),(-6.30,9.3),(-9.63,9.3)]
for ob in (body,seal,lid):
    subtract(ob,prism('Keyed rear corner tool',cut_corner,-2.5,.9,alloy))
key=prism('Fixed orientation key',[(-9.13,8.75),(-6.86,6.48),(-6.86,8.75)],-2.48,.18,oxide)
bevel(key,.07)
bevel(cylinder('Location dowel',guide_x,guide_y,.235,-2.42,-1.15,steel),.065)
on_filter(bevel(annulus('Dowel lead-in bush',guide_x,guide_y,.60,.30,-1.89,-1.58,steel),.02))
field_x0,field_x1=-26.05,-16.38
pts=[]; faces=[]
pleats=15
pitch=(field_x1-field_x0)/pleats
for j in range(pleats):
    x=field_x0+pitch*j
    for xx,zz in [(x,-.40),(x+.055*pitch,-.378),(x+.45*pitch,.105),(x+.52*pitch,.125),(x+.59*pitch,.096)]:
        pts.extend([(xx,-5.24,zz),(xx,1.81,zz)])
pts.extend([(field_x1,-5.24,-.40),(field_x1,1.81,-.40)])
for j in range(len(pts)//2-1): faces.append((2*j,2*j+2,2*j+3,2*j+1))
on_filter(mesh('Continuous pleated media below glazing',pts,faces,media))
for x in (-23.6,-18.8):
    subtract(lid,rect('Pleat viewing port',x-1.50,x+1.50,-4.6,1.2,-2.2,1,panel,.24))
    surround=on_filter(rect('Window gasket',x-1.56,x+1.56,-4.66,1.26,.26,.365,rubber,.24))
    subtract(surround,rect('Inside the window seal',x-1.40,x+1.40,-4.49,1.09,.1,.5,rubber,.19))
    on_filter(bevel(rect('Sealed flush sight glass',x-1.416,x+1.416,-4.502,1.102,.296,.346,sight,.18),.023))
well=(-21.25,-13.97,5.07,7.98)
subtract(lid,rect('Finger well opening',*well,-1.1,1,panel,.58))
cup=on_filter(rect('Sealed finger scoop',-21.38,-13.84,4.94,8.12,-.91,.33,dark,.70))
subtract(cup,rect('Finger space',-21.19,-14.03,5.13,7.92,-.73,.61,dark,.51))
bevel(cup,.075)
bevel(lid,.06)
for x in (-27.18,-8.25):
    for y in (-7.15,6.19 if x>-10 else 7.15):
        on_filter(hex_screw('Captive cover fastener',x,y,.36,.435))

def at_pivot(obj,rig):
    obj.parent=rig
    obj.matrix_parent_inverse=Matrix.Translation(-rig.location)
    return obj

def rail(name, edge, sign, profile, y0, y1, mat):
    outline=[(edge+sign*u,z) for u,z in profile]
    ob=prism(name,outline,-y1,-y0,mat)
    ob.data.transform(Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1))))
    return bevel(ob,.036)

intermediate=group('Telescopic intermediate runners')
for outer,sign in [(-31.92,1),(11.98,-1)]:
    rail('Fixed folded channel',outer,sign,
         [(0,.32),(.88,.32),(.88,.44),(.15,.44),(.15,1.49),(.73,1.49),(.73,1.60),(0,1.60)],
         -12.85,14.50,oxide)
    attach(rail('Intermediate ball track',outer,sign,
         [(.24,.52),(.89,.52),(.89,.64),(.39,.64),(.39,1.24),(.83,1.24),(.83,1.36),(.24,1.36)],
         -11.65,13.0,alloy),intermediate)
    on_drawer(rail('Inner runner and drawer bracket',outer,sign,
         [(.48,.74),(.65,.74),(.65,.87),(.98,.87),(.98,1.70),(.82,1.70),(.82,1.03),(.48,1.03)],
         -11.70,12.10,steel))
for x in (-31.78,11.86):
    bevel(rect('Runner stop at rear',x-.25,x+.25,13.6,14.38,.35,1.37,rubber,.12),.08)

# Folded cabinet skin. A real opening in the front crossmember accepts the sleeve.
for a,b in ((-32.35,-32.02),(12.03,12.65)):
    bevel(rect('Cabinet side return',a,b,-13.47,16.25,-5.35,1.48,panel,.12),.085)
front=rect('U-notched front crossmember',-32.32,12.62,-13.60,-13.04,-5.35,.32,panel,.12)
subtract(front,rect('Entrance of receiving groove',-5.04,5.04,-14,-12.60,-2.67,1,panel,.14))
bevel(front,.10)
back=rect('Rear bulkhead',-32.32,12.62,15.9,16.34,-5.35,1.51,panel,.12)
for x,y in ((-25.2,12.75),(-10.4,11.40)):
    # Make a transverse gland at the actual centre of the rear penetration.
    bend_x=x-1.4 if x<-20 else x+1.4
    def rear_fitting(name,r,z0,z1,facets,mat):
        item=prism(name,circle(r,facets),z0,z1,mat)
        item.data.transform(Matrix.Translation((bend_x,0,.82)) @ Matrix.Rotation(-pi/2,4,'X'))
        return item
    subtract(back,rear_fitting('Hose gland aperture',.50,15.6,16.7,40,steel))
    collar=rear_fitting('Rear hose gland',.69,15.65,16.45,6,steel)
    subtract(collar,rear_fitting('Hose bore',.44,15.40,16.7,40,steel))
    bevel(collar,.055)
    dx=bend_x-x
    tube('Service fluid hose',[(x,y,.84),(x,y+.46,.84),(x+.18*dx,y+.74,.84),
         (x+.78*dx,y+.98,.83),(bend_x,y+1.24,.82),(bend_x,16.68,.82)],.385,rubber)
bevel(back,.06)

# Deliberately local profiling: the nominal 90 mm U is unchanged beyond its lead-in.
for side in (-1,1):
    strike=rect('Replaceable mouth wear shoe',0,1.02,0,2.14,-.13,.04,alloy,.22)
    strike.location=(4.87 if side==1 else -5.89,-12.35,.38)
    for v in strike.data.vertices:
        v.co.x+=side*.14*(1-v.co.y/2.14)
    bevel(strike,.033)
    hex_screw('Mouth shoe retaining screw',side*5.46,-11.22,.18,.43)

# One cross-shaft carries both pressing toes and the ribbed thumb lever.
lock=group('Cross shaft and filter latch')
lock.location=(-17.65,-10.32,.78)
for x in (-26.8,-18.55,-9.35):
    bracket=yz_extrusion('Bushed latch bearing',[(-10.96,.32),(-9.65,.32),(-9.72,.84),
               (-9.88,1.12),(-10.14,1.23),(-10.54,1.22),(-10.85,1.04)],x-.23,x+.23,oxide)
    subtract(bracket,axle('Pivot bore',-10.32,.78,.27,x-.4,x+.4,steel))
    bevel(bracket,.055)
at_pivot(bevel(axle('Latch spindle',-10.32,.78,.24,-27.21,-8.9,steel),.045),lock)
for x in (-24.12,-11.20):
    bearing=axle('Cam hub',-10.32,.78,.43,x-.45,x+.45,steel)
    subtract(bearing,axle('Shaft seat',-10.32,.78,.241,x-.55,x+.55,steel))
    at_pivot(bevel(bearing,.05),lock)
    toe=yz_extrusion('Cam finger',[(-10.46,.61),(-10.52,.87),(-10.22,1.14),
        (-9.5,1.17),(-8.36,1.08),(-7.67,.80),(-7.61,.61),(-8.21,.61),(-8.58,.78),(-9.74,.74)],
        x-.40,x+.40,alloy)
    at_pivot(bevel(toe,.075),lock)
    at_pivot(bevel(rect('Pressure shoe',x-.43,x+.43,-8.24,-7.62,.53,.68,oxide,.11),.044),lock)
    on_filter(bevel(rect('Cam contact land',x-.62,x+.62,-8.37,-7.42,.421,.53,steel,.14),.034))
lever=yz_extrusion('Ribbed latch operating lever',[(-10.63,.59),(-10.67,.87),(-10.39,1.07),
    (-9.75,1.11),(-9.11,1.19),(-7.61,1.24),(-7.46,1.02),(-7.62,.85),(-9.13,.89),(-9.86,.67)],
    -17.98,-15.16,oxide)
at_pivot(bevel(lever,.085),lock)
pad=rect('Ochre release tab',-17.80,-15.34,-9.13,-7.69,1.105,1.305,thumb,.23)
for y in (-8.82,-8.51,-8.20):
    subtract(pad,rect('Thumb groove',-17.53,-15.62,y-.042,y+.042,1.25,1.40,thumb,.035))
at_pivot(bevel(pad,.035),lock)
for x in (-26.98,-9.02):
    at_pivot(bevel(axle('Spindle end shoulder',-10.32,.78,.31,x-.09,x+.09,alloy),.025),lock)

bail=group('Folding filter handle')
bail.parent=filter_element
bail.location=(-17.64,3.48,.66)
for x in (-21.23,-14.05):
    on_filter(bevel(rect('Handle hinge foot',x-.34,x+.34,2.92,3.92,.41,.80,oxide,.20),.075))
    on_filter(bevel(axle('Handle pivot pin',3.48,.66,.21,x-.45,x+.45,steel),.035))
bow=tube('Bent folding bail',[(-21.23,3.49,.67),(-21.17,4.07,.69),(-20.93,6.47,.71),
        (-20.72,6.84,.71),(-20.31,7.00,.71),(-14.96,7.00,.71),(-14.56,6.84,.71),
        (-14.34,6.47,.71),(-14.09,4.07,.69),(-14.05,3.49,.67)],.18,alloy)
at_pivot(bow,bail)
at_pivot(bevel(axle('Grip on the folding bail',7.0,.71,.30,-20.12,-15.12,rubber),.12),bail)
for v in (-19.72,-15.52):
    at_pivot(bevel(axle('Handle ferrule',7.0,.71,.29,v-.085,v+.085,steel),.025),bail)

# The dry screen flex has a fixed plug and a returning loop. A half-travel bend
# keeps the flexible path's length constant throughout the full drawer stroke.
fx, fw, fy, my, turn, radius, z_low = 10.53,.44,-9.65,-6.40,12.17,.355,.65
def flex_points(travel):
    turn_y=turn+travel/2
    return [(fy,z_low)]+[(turn_y+radius*sin(pi*i/24),z_low+radius*(1-cos(pi*i/24)))
            for i in range(25)]+[(my+travel,z_low+2*radius)]

flexes=[]
def flex_band(name, x, width, offset, mat):
    def verts(travel):
        return [(xx,y,z+offset) for y,z in flex_points(travel) for xx in (x-width/2,x+width/2)]
    vs=verts(0)
    ob=mesh(name,vs,[(i,i+1,i+3,i+2) for i in range(0,len(vs)-2,2)],mat)
    ob.shape_key_add(name='Shut')
    key=ob.shape_key_add(name='Full extension')
    for point,co in zip(key.data,verts(-26.5)): point.co=co
    flexes.append(key)
    return ob
flex=flex_band('Laminated rolling screen flex',fx,fw,0,oxide)
thick=flex.modifiers.new('Film thickness','SOLIDIFY')
thick.thickness=.024
for x in (fx-.12,fx+.12):
    flex_band('Copper trace on flex',x,.044,.020,copper)
bevel(rect('Fixed flex strain relief',10.19,10.84,fy-.54,fy+.10,.32,.72,oxide,.12),.055)
on_drawer(bevel(rect('Travelling flex plug',10.19,10.85,my-.42,my+.14,1.31,1.72,oxide,.12),.055))
bevel(rect('Transducer electrical plug',7.55,8.57,.84,1.61,.60,.99,oxide,.12),.05)
tube('Transducer harness',[(8.07,1.26,.81),(8.07,.45,.80),(8.26,.05,.76),(9.64,-.48,.69),
     (9.9,-.84,.65),(9.90,-8.96,.65),(10.07,-9.30,.65),(fx,fy,.65)],.107,rubber)
for y in (-2.8,-7.4):
    bevel(rect('Harness clamp',9.66,10.14,y-.16,y+.16,.32,.81,oxide,.08),.045)

scene.world=bpy.data.worlds.new('Soft industrial light')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.55,.63,.72,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.28
def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,size,color,point):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power
    data.shape='DISK'
    data.size=size
    data.color=color
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=loc
    aim(obj,point)
area('Large window',(-37,-20,45),37000,26,(.90,.96,1),(-4,0,0))
area('Warm wall reflection',(29,24,32),27500,21,(1,.88,.72),(-2,0,0))
area('Front fill',(18,-38,23),8600,18,(.82,.90,1),(0,-2,0))
bevel(rect('Cabinet base skin',-32.35,12.65,-13.62,16.35,-5.61,-5.30,panel,.4),.075)
rect('Studio bench',-120,120,-140,90,-6.0,-5.62,ground,.7)
camdata=bpy.data.cameras.new('Inspection camera')
cam=bpy.data.objects.new('Inspection camera',camdata)
scene.collection.objects.link(cam)
scene.camera=cam
camdata.type='ORTHO'
camdata.clip_end=500
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=8
scene.render.resolution_x,scene.render.resolution_y=1400,900
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
def render(name,loc,look,width):
    cam.location=loc
    aim(cam,look)
    camdata.ortho_scale=width
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)

# The stored native spare is optional in the scene. Both it and its three
# rubber seats follow the same carriage during the loaded local sweep.
with bpy.data.libraries.load(str(EVIDENCE/'PumpCore738r3'/'C02-service.blend'),link=False) as (_,assets):
    assets.objects=['SM_K01_C02_Cartridge']
stock=assets.objects[0]
scene.collection.objects.link(stock)
stock.data.transform(Matrix.Scale(100.0,4))
stock.location=(0,0,4.25)
stock.rotation_euler.z=pi
on_drawer(stock)
for i,slot in enumerate(stock.data.materials):
    name=slot.name.split('.')[0]
    if name in color_slots:
        stock.data.materials[i]=thumb if name=='mat_0254' else color_slots[name]
stock.name='C-02 spare - toggle for loaded drawer'
stock.hide_render=True
stock.hide_set(True)

def channel(ob, attr, index, key_values):
    for frame,value in key_values:
        getattr(ob,attr)[index]=value
        ob.keyframe_insert(data_path=attr,index=index,frame=frame)

extension=[(1,0),(5,0),(21,-26.5),(75,-26.5),(92,0),(96,0)]
channel(drawer,'location',1,extension)
channel(intermediate,'location',1,[(f,y/2) for f,y in extension])
for key in flexes:
    for f,y in extension:
        key.value=-y/26.5
        key.keyframe_insert(data_path='value',frame=f)
channel(lock,'rotation_euler',0,[(1,0),(24,0),(34,radians(108)),(65,radians(108)),(73,0),(96,0)])
channel(bail,'rotation_euler',0,[(1,0),(34,0),(40,radians(88)),(60,radians(88)),(65,0),(96,0)])
channel(filter_element,'location',2,[(1,0),(40,0),(49,9.4),(53,9.4),(60,0),(96,0)])
channel(filter_element,'location',1,[(1,0),(45,0),(49,3.3),(53,3.3),(56,0),(96,0)])
scene.frame_start,scene.frame_end=1,96
scene.render.fps=16
for f,n in [(1,'合拢'),(21,'抽屉拉出'),(34,'两只压脚退开'),(40,'提环竖起'),
            (49,'滤匣提出'),(60,'重新落座'),(73,'扣紧'),(92,'抽屉归位')]:
    scene.timeline_markers.new(n,frame=f)

def objects_starting(name):
    return [o for o in scene.objects if o.name.startswith(name)]

def bounds(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts=[ev.matrix_world @ Vector(v) for v in ev.bound_box]
    return [(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]

def bvh(ob):
    from mathutils.bvhtree import BVHTree
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh()
    try:
        points=[ev.matrix_world @ v.co for v in me.vertices]
        return BVHTree.FromPolygons(points,[p.vertices[:] for p in me.polygons])
    finally:
        ev.to_mesh_clear()

def check_assembly():
    toes=objects_starting('Cam finger')+objects_starting('Pressure shoe')
    fixed_rail=objects_starting('Fixed folded channel')[0]
    mid_rail=objects_starting('Intermediate ball track')[0]
    end_rail=objects_starting('Inner runner and drawer bracket')[0]
    installed_off=None
    least_slot_clearance=float('inf')
    min_fixed_overlap=min_inner_overlap=float('inf')
    max_flex_error=0
    reference_length=None
    minimum_stock_height=float('inf')
    changed_fixed=[fixed,cheek,lip,front,sensor]+objects_starting('Replaceable mouth wear shoe')
    stationary_hardware=changed_fixed+[back,cover,basin]+objects_starting('Runner stop at rear')+objects_starting('Fixed folded channel')+objects_starting('Rear hose gland')
    tray_obstacles=[cover,lever,pad,bow]+objects_starting('Service fluid hose')+objects_starting('Grip on the folding bail')
    for f in (1,9,13,17,21,29,34,40,44,49,60,67,73,84,92):
        scene.frame_set(f)
        drawer_y=drawer.location.y
        offset=stock.matrix_world.translation-saddle.matrix_world.translation
        if installed_off is None: installed_off=offset.copy()
        assert (offset-installed_off).length<.0001,('spare slipped',f)
        a,b,c=[bounds(o)[1] for o in (fixed_rail,mid_rail,end_rail)]
        def overlap(a,b): return min(a[1],b[1])-max(a[0],b[0])
        min_fixed_overlap=min(min_fixed_overlap,overlap(a,b))
        min_inner_overlap=min(min_inner_overlap,overlap(b,c))
        sleeve_tree=bvh(sleeve)
        for ob in changed_fixed:
            assert not sleeve_tree.overlap(bvh(ob)),('sleeve',f,ob.name)
        screen_tree=bvh(carrier)
        for ob in tray_obstacles+[lid]:
            assert not screen_tree.overlap(bvh(ob)),('sliding frame contacts hardware',f,ob.name)
        if f<=21 or f>=75:
            obstacle_top=max(bounds(ob)[2][1] for ob in stationary_hardware+tray_obstacles+[lid])
            minimum_stock_height=min(minimum_stock_height,bounds(stock)[2][0]-obstacle_top)
        face=bvh(lid)
        for toe in toes:
            assert not face.overlap(bvh(toe)),('finger clips filter lid',f,toe.name)
        assert not bvh(body).overlap(bvh(key_block)),('key interferes',f)
        # Read the live shape key, not the authored formula for its bend centre.
        sk=flex.data.shape_keys.key_blocks
        v=sk['Full extension'].value
        centers=[]
        for i in range(0,len(sk['Shut'].data),2):
            edges=[sk['Shut'].data[j].co.lerp(sk['Full extension'].data[j].co,v) for j in (i,i+1)]
            centers.append((edges[0]+edges[1])/2)
        assert abs(centers[-1].y-(my+drawer_y))<.001
        length=sum((b-a).length for a,b in zip(centers,centers[1:]))
        if reference_length is None: reference_length=length
        max_flex_error=max(max_flex_error,abs(length-reference_length))
        if abs(drawer_y)<.001:
            least_slot_clearance=min(least_slot_clearance,SLOT-max(abs(t) for t in bounds(sleeve)[0]))
    assert max_flex_error<.002 and min(min_fixed_overlap,min_inner_overlap)>9
    scene.frame_set(21)
    cam_samples=[bounds(o)[2][0] for o in objects_starting('Pressure shoe')]
    land_z=max(bounds(o)[2][1] for o in objects_starting('Cam contact land'))
    assert all(abs(z-land_z)<.035 for z in cam_samples),(cam_samples,land_z)
    closed_gap=bounds(carrier)[2][0]-max(bounds(o)[2][1] for o in objects_starting('Ochre release tab')+toes)
    assert closed_gap>.25,closed_gap
    scene.frame_set(34)
    release_gap=bounds(body)[1][0]-max(bounds(o)[1][1] for o in toes)
    assert release_gap>1.0,release_gap
    assert least_slot_clearance>.28
    assert minimum_stock_height>1.8,minimum_stock_height
    return dict(scope='Local articulated Blender assembly; includes the real C-02 spare mesh on the proposed moving carriage.',
                units='cm, mesh-evaluated unless marked nominal',drawerStroke=26.5,
                nominalSlotWidth=9,nominalSleeveOD=8.4,measuredSideClearance=round(least_slot_clearance,3),
                lockedScreenToLatch=round(closed_gap,3),releasedToesBehindFilter=round(release_gap,3),
                minimumRunnerOverlap=[round(min_fixed_overlap,3),round(min_inner_overlap,3)],
                screenFlexCentreline=round(reference_length,3),maxFlexLengthDifference=round(max_flex_error,6),
                fixedPressureTaps=['left inlet gallery','right return gallery'],
                stockStayedOnSaddle=True,stockVerticalSeparationFromCheckedHardware=round(minimum_stock_height,3),
                openedWithSpare='local drawer assembly only',published=False)

key_block=next(o for o in scene.objects if o.name.startswith('Fixed orientation key'))
record=check_assembly()
(OUT/'fit.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')

def camera(loc,look,width):
    cam.location=loc
    aim(cam,look)
    camdata.ortho_scale=width

main_cam=((12,-67,53),(-9.9,-10.3,1.2),63.5)
scene.frame_set(21)
camera(*main_cam)
for area_ui in bpy.context.screen.areas:
    if area_ui.type=='VIEW_3D':
        space=area_ui.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
scene.render.resolution_x,scene.render.resolution_y=1536,960
scene.render.threads=6
scene.cycles.samples=22
scene.render.filepath='//'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01-A-filter-service.blend'),compress=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'check' not in args:
    render('01-open-work-position',*main_cam)
    render('02-latch-seated',(-25,-35,19),(-17.4,-6,.6),30.0)
    scene.frame_set(50)
    render('03-filter-released',(-34,-51,31),(-18.0,.65,4.1),39)
    scene.frame_set(21)
    render('04-socket-and-sensor',(22,-46,45),(1.0,.3,.3),35)
    stock.hide_set(False)
    stock.hide_render=False
    scene.frame_set(1)
    render('05-stock-closed',(21,-72,52),(-8.3,-.2,8.8),64.2)

