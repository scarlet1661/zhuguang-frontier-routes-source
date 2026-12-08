"""B galley. Editable construction in K-01 ship centimetres; only isolated FBX output."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from galley_berth_pocket_model import emit

OUT = geo.STUDY / 'galley-dining-b/galley/model'
POCKET = geo.STUDY / 'galley-berth-pocket-c/fitted/model'
LOWER = geo.STUDY.parent / 'K01GalleySinkStudy/lower-cabinets/inset-a'
PAINT, STEEL, DARK, FRAME = 'mat_0001','mat_0002','mat_0000','mat_0233'
CASE,OLIVE,WOOD,CERAMIC,BROWN = 'mat_0018','mat_0031','mat_0116','mat_0131','mat_0132'
GLASS='OvenGlass'
parts={}


def group(label,host):
    p=geo.Part(label)
    parts[label]=(host,p)
    return p


def section(x0,x1,z0,z1,r,y):
    return geo.plane(geo.ring(x0,x1,z0,z1,r,5),y)


def frame(p,outer,inner,y0,y1,finish):
    p.loft([section(*outer,y0),section(*outer,y1),section(*inner,y1),section(*inner,y0)],finish)


def plate(p,box,r,z0,z1,finish):
    x0,x1,y0,y1=box
    edge=min(.19,(z1-z0)*.38,r*.40)
    p.loft([[(x,y,z) for x,y in geo.ring(x0+a,x1-a,y0+a,y1-a,r-a,5)]
            for a,z in ((edge,z0),(0,z0+edge),(0,z1-edge),(edge,z1))],finish,False,True)


def lathe(p,x,y,profile,finish,n=40):
    p.loft([[(x+r*math.cos(math.tau*i/n),y+r*math.sin(math.tau*i/n),z)
             for i in range(n)] for r,z in profile],finish,False,True)


def rod(p,path,radius,finish,n=12):
    points=[Vector(point) for point in path]
    profiles=[]
    radius=[radius]*len(path) if isinstance(radius,(int,float)) else radius
    # Transport the first section's transverse axis over each change of direction.
    side=None
    for j,point in enumerate(points):
        axis=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
        if side is None:
            side=axis.cross(Vector((0,0,1)) if abs(axis.z)<.93 else Vector((1,0,0))).normalized()
        side=(side-axis*side.dot(axis)).normalized()
        other=axis.cross(side)
        profiles.append([tuple(point+radius[j]*(side*math.cos(k*math.tau/n)+other*math.sin(k*math.tau/n))) for k in range(n)])
    p.loft(profiles,finish,False,True)


def face_disc(p,x,y,z,rs,finish):
    p.loft([[(x+r*math.cos(i*math.tau/36),d,z+r*math.sin(i*math.tau/36)) for i in range(36)] for r,d in rs],finish,False,True)


def fridge():
    p=group('B01 Tower folded carcass',199)
    # The original C worktop bridge occupies this site and is removed in the assembly below.
    left,right,front,back=-190.48,-152.02,-198.60,-286.
    p.slab((left,right,1.73,10.6),front-3.,back,1.35,.37,FRAME)
    for a,b in ((left,left+1.42),(right-1.42,right)):
        p.slab((a,b,9.90,212.),front+.04,back,.58,.27,CASE)
    for low,high in ((10.,11.4),(44.3,45.45),(151.9,153.40),(186.3,187.7),(210.5,212)):
        p.slab((left+1.42,right-1.42,low,high),front,back,.5,.22,CASE)
    p.slab((left+1.42,right-1.42,11.41,210.48),back+1.15,back,.85,.18,CASE)
    # An enclosed body behind the four-sided seal; the open crockery niche above has visible depth.
    p.slab((left+1.47,right-1.47,45.55,151.80),front-.68,back+1.20,1.65,.46,FRAME)
    p.slab((left+1.42,right-1.42,153.4,186.3),-232.4,-234.,1.0,.29,BROWN)
    for low,high in ((13.5,36.8),(188.2,209.95)):
        p.slab((left+1.64,right-1.64,low,high),front+.25,front-1.12,1.17,.28,PAINT)
        # Lip of the front with physical finger clearance behind the return.
        z=(high-4.3 if low<40 else low+4.7)
        rod(p,[(left+12,front+.23,z),(left+12.6,front+1.8,z),(left+13.3,front+2.13,z),
               (right-13.3,front+2.13,z),(right-12.6,front+1.8,z),(right-12,front+.23,z)],.58,STEEL)
    # Fixed vent, separate blades angled into the passage, under the door; intake remains open.
    p.slab((left+2.,right-2.,37.15,44.15),front-.59,front-1.60,.85,.22,DARK)
    for z in (38.1,40.22,42.34):
        p.loft([[(x,y,h) for y,h in ((front-.58,z-.12),(front+.19,z+.51),(front+.15,z+.75),(front-.65,z+.10))]
                for x in (left+3.25,right-3.25)],CASE,False,True)
    d=group('B02 Insulated leaf, perimeter seal and handle',199)
    frame(d,(left+1.49,right-1.49,45.72,151.55,2.25),(left+2.64,right-2.64,46.88,150.39,1.41),front-.67,front+.20,DARK)
    d.slab((left+2.20,right-2.20,46.39,150.89),front+1.65,front-.45,2.02,.65,OLIVE)
    x=left+6.25
    for z in (71.4,123.6):
        d.slab((x-1.30,x+1.30,z-2.17,z+2.17),front+2.03,front+1.57,.88,.15,FRAME)
    rod(d,[(x,front+1.92,70.68),(x,front+3.0,71.10),(x,front+5.3,72.6),(x,front+6.05,74.75),
           (x,front+6.05,120.25),(x,front+5.42,122.45),(x,front+3.20,124.1),(x,front+1.92,124.20)],
           (1.07,1.04,1.01,1.03,1.03,1.01,1.04,1.07),STEEL,16)
    # End returns of the restraint are mechanically attached to opposing side jambs.
    for z in (158.5,162.55):
        rod(p,[(left+1.30,front-.35,z),(left+2.65,front+.14,z),(right-2.65,front+.14,z),(right-1.30,front-.35,z)],.42,STEEL)


def crockery():
    b=group('B03 Nested stoneware bowls',1345)
    s=group('B04 Glazed serving dishes and low plate stack',1347)
    def bowl(part,x,y,z,r,h):
        profile=[(.38*r,z),(.40*r,z+.35),(.44*r,z+.57),(.69*r,z+1.20),(.88*r,z+.52*h),
                 (.99*r,z+.92*h),(r,z+h),(.983*r,z+h+.17),(.95*r,z+h+.18),(.93*r,z+h),
                 (.84*r,z+.53*h),(.65*r,z+1.41),(.38*r,z+.86),(.15*r,z+.83)]
        lathe(part,x,y,profile,CERAMIC)
    # Feet sit inside one another's bowl curve (same lead on both nested sets).
    for i in range(3): bowl(b,-178.25,-210.0,153.42+i*3.10,9.04,7.0)
    for i in range(2): bowl(s,-161.64,-210.6,153.42+i*2.93,6.69,5.96)
    for i in range(3): bowl(s,-170.5,-226.1,153.42+i*1.28,8.70,2.1)


def oven():
    f=group('B05 Folding oven door, viewing glass and selector fascia',171)
    lo,hi,front=-135.72,-67.68,-197.48
    # One door outline around the actual free aperture and a separate rotary fascia above it.
    frame(f,(lo,hi,20.99,72.32,1.62),(-130.6,-72.8,27.3,66.1,1.94),front-1.75,front,PAINT)
    frame(f,(-132.65,-70.76,24.72,68.93,2.11),(-129.8,-73.58,28.18,65.20,1.71),front-.04,front+.17,FRAME)
    f.slab((-129.88,-73.50,28.12,65.26),front-.32,front-.55,1.72,.063,GLASS)
    f.slab((lo,hi,72.85,87.73),front-.14,front-1.79,1.12,.31,CASE)
    for x in (-119.3,-84.05):
        face_disc(f,x,0,80.17,[(3.50,front-.12),(3.72,front+.05),(3.72,front+.30),(3.48,front+.44)],FRAME)
        face_disc(f,x,0,80.17,[(2.73,front+.41),(2.86,front+.79),(2.88,front+2.13),(2.53,front+2.39)],STEEL)
        f.slab((x-.19,x+.19,80.45,82.22),front+2.47,front+2.36,.12,.035,DARK)
        for deg in (-64,-32,0,32,64):
            a=math.radians(deg); xx=x+4.52*math.sin(a); zz=80.17+4.52*math.cos(a)
            rod(f,[(xx,front-.12,zz),(xx+.46*math.sin(a),front-.12,zz+.46*math.cos(a))],.087,DARK,8)
    h=group('B06 Oven door pull',1335)
    rod(h,[(-130.3,front+.20,69.98),(-129.85,front+2.9,69.98),(-128.95,front+4.45,69.98),
           (-127.90,front+4.92,69.98),(-76.6,front+4.92,69.98),(-75.1,front+4.45,69.98),(-74.3,front+2.9,69.98),(-73.9,front+.20,69.98)],1.08,STEEL,16)
    tub=group('B07 Enamel oven cavity and welded racks',171)
    # The original eight-centimetre routed shelf is cut through in the cumulative cabinet below.
    tub.loft([section(*s) for s in ((-132.0,-71.4,25.7,68.,1.72,-200.0),(-131.2,-72.2,26.5,67.2,1.38,-201.4),
                   (-130.8,-72.6,26.9,66.8,1.15,-240.35),(-129.5,-73.9,28.15,65.52,.98,-241.28))],FRAME,False,False)
    tub.slab((-130.3,-73.1,27.75,65.98),-241.27,-242.36,1.36,.23,DARK)
    for z in (40.27,54.7):
        for x in (-129.37,-74.02):
            tub.box(x-.48,x+.48,-237.,-202.,z-1.19,z-.34,FRAME)
        rod(tub,[(-129.2,-202.35,z),(-129.2,-237.,z),(-74.12,-237.,z),(-74.12,-202.35,z),(-129.2,-202.35,z)],.42,STEEL,10)
        for x in np.arange(-126.4,-75.,4.00): rod(tub,[(x,-236.65,z),(x,-202.80,z)],.30,STEEL,8)


def stove():
    s=group('B08 Induction hob, ceramic and zone markings',178)
    plate(s,(-147.9,-86.65,-250.55,-193.2),1.55,108.16,108.70,FRAME)
    plate(s,(-147.57,-86.98,-250.22,-193.52),1.36,108.69,109.01,DARK)
    for x,y,r in ((-131.5,-226.,11.6),(-103.9,-230.7,9.42),(-105.,-207.4,8.76)):
        # A thin grey fired ring (slender width, no emission or riding geometry).
        cs=[[(x+rr*math.cos(i*math.tau/48),y+rr*math.sin(i*math.tau/48),z) for i in range(48)]
            for rr,z in ((r,109.014),(r,109.029),(r-.203,109.029),(r-.203,109.014))]
        s.loft(cs,FRAME)
    p=group('B09 Fitted saucepan body and riveted grip',179)
    x,y,z=-131.5,-226.,109.04
    profile=[(9.2,z),(10.17,z+.18),(10.58,z+.84),(10.98,z+2.09),(11.32,z+12.96),
             (11.58,z+13.26),(11.58,z+13.54),(11.26,z+13.75),(10.95,z+13.55),(10.62,z+12.76),
             (10.34,z+2.25),(9.66,z+1.04),(8.4,z+.86)]
    lathe(p,x,y,profile,STEEL,56)
    rod(p,[(x+10.7,y,z+9.0),(x+12.1,y-.2,z+10.),(x+15.,y-.65,z+10.6),
           (x+27.6,y-3.9,z+13.50),(x+28.8,y-4.13,z+13.70)],(.89,1.02,.95,1.14,.92),FRAME,14)
    lid=group('B10 Spun lid and bakelite knob',1343)
    lathe(lid,x,y,[(9.90,z+12.85),(10.85,z+13.09),(11.54,z+13.39),(11.57,z+13.75),(11.29,z+13.90),
                   (9.4,z+14.30),(6.3,z+15.05),(2.49,z+15.36)],STEEL,56)
    lathe(lid,x,y,[(2.15,z+15.36),(2.31,z+15.58),(1.7,z+15.90),(1.45,z+16.7),(1.80,z+17.45),
                   (2.29,z+17.82),(2.24,z+18.11),(1.92,z+18.23)],DARK,32)


def utensils():
    p=group('B11 Wall rail, return mounts and removable-tools',1348)
    # Place the hanging tools on a wall plate brought forward to the backsplash, with return brackets.
    y=-300.2
    for x in (-114.5,-40.6):
        p.slab((x-1.95,x+1.95,143.22,147.68),-307.60,-309.10,.60,.19,PAINT)
        rod(p,[(x,-307.65,145.45),(x,-304.7,145.45),(x,y,145.45)],.57,STEEL)
    rod(p,[(-114.50,y,145.45),(-40.60,y,145.45)],.55,STEEL)
    h=group('B12 Insulated grips, lap joints and hooks',1344)
    for x in (-104.,-90.65):
        path=[(x,y-1.3,144.1),(x,y-1.15,146.),(x,y-.42,146.51),(x,y+.58,146.45),
             (x,y+1.12,145.79),(x,y+1.35,143.86),(x,y+1.36,142.31)]
        rod(h,path,.29,STEEL,10)
        h.slab((x-.97,x+.97,131.21,142.92),y+1.79,y+.94,.77,.23,DARK)
        for z in (132.55,141.12): face_disc(h,x,0,z,[(.24,y+1.78),(.24,y+1.84)],STEEL)
        rod(p,[(x,y+1.43,131.35),(x,y+1.41,127.10),(x,y+1.77,123.80),(x,y+2.63,121.76)],.53,STEEL)
    # Rolled lip and hollow stamped ladle, visible from the aisle.
    xx,yy,zz=-104.,y+2.0,118.61
    hoops=[]
    for r,depth in ((.18,-.95),(.52,-.32),(.80,.40),(.99,1.36),(1.,1.56),(.96,1.67),(.84,1.03),(.54,.12),(.16,-.70)):
        hoops.append([(xx+3.45*r*math.cos(i*math.tau/36),yy+depth,zz+3.86*r*math.sin(i*math.tau/36)) for i in range(36)])
    p.loft(hoops,STEEL,False,True)
    # A turner formed from separate fingers welded to one shoulder; real gaps remain between them.
    xx=-90.65
    p.slab((xx-3.23,xx+3.23,120.38,122.63),y+2.95,y+2.49,.86,.17,STEEL)
    for dx in (-2.61,-.87,.87,2.61):
        p.slab((xx+dx-.60,xx+dx+.60,115.1,120.62),y+2.95,y+2.49,.52,.16,STEEL)
    p.slab((xx-3.17,xx+3.17,114.44,115.69),y+2.95,y+2.49,.52,.16,STEEL)
    # Extractor seats against the flat rear soffit, aft of the existing working light.
    p.loft([[(-143.90,sy,z),(-90.55,sy,z),(-90.55,ey,z),(-143.90,ey,z)]
            for sy,ey,z in ((-274.,-235.2,150.23),(-274.,-232.25,153.42),(-274.,-232.25,155.09))],CASE,False,True)
    plate(p,(-142.32,-92.13,-273.03,-237.35),.91,149.85,150.31,FRAME)
    # Longitudinal grease baffles form a recessed field underneath the rim.
    for x in np.arange(-140.4,-93.4,1.96):
        p.loft([[(x+a,edge,z) for a,z in ((-.47,149.91),(.19,149.46),(.40,149.54),(-.13,150.05))]
                for edge in (-271.5,-238.8)],STEEL,False,True)
    for x in (-142.3,-92.2): face_disc(p,x,0,152.55,[(.40,-232.91),(.40,-232.59)],FRAME)


def boards():
    p=group('B13 Work board, lifting bore and draining holder',1346)
    plate(p,(-83.1,-53.0,-233.4,-199.0),1.60,108.20,109.54,WOOD)
    # The other board is parked vertically; the bore is modelled through both faces.
    x0,x1,z0,z1=-76.7,-58.4,112.8,138.7
    xc,zc=x1-3.25,z1-3.08
    rr=1.30
    sections=[]
    for inset,y1 in ((.18,-298.95),(0,-299.14),(0,-300.4),(.18,-300.58)):
        xlo,xhi,zlo,zhi=x0+inset,x1-inset,z0+inset,z1-inset
        outer=geo.ring(xlo,xhi,zlo,zhi,1.31-inset,6)
        # Clip the outline on the horizontal through the hole to form two plain n-gons on each side.
        cut=[]
        for i,pt in enumerate(outer):
            other=outer[(i+1)%len(outer)]; cut.append(pt)
            if (pt[1]-zc)*(other[1]-zc)<0: cut.append((pt[0],zc))
        a=p.loop([(x,y1,z) for x,z in cut]); n=24
        hole=p.loop([(xc+rr*math.cos(j*math.tau/n),y1,zc+rr*math.sin(j*math.tau/n)) for j in range(n)])
        il,ir=(next(i for i,(xx,zz) in enumerate(cut) if abs(xx-x)<.001 and abs(zz-zc)<.001) for x in (xlo,xhi))
        if inset:
            p.face(a[ir:]+a[:il+1]+hole[:13][::-1],WOOD)
            p.face(a[il:ir+1]+[hole[0],*hole[12:][::-1]],WOOD)
        sections.append((a,hole))
    for lower,upper in zip(sections,sections[1:]):
        for a,b in zip(lower,upper):
            for i in range(len(a)):
                j=(i+1)%len(a); p.face([a[i],a[j],b[j],b[i]],WOOD)
    p.slab((x0-.84,x1+.84,112.10,113.21),-298.29,-304.46,.44,.15,BROWN)
    for x in (x0+.35,x1-.35):
        p.slab((x-1.01,x+1.01,112.79,116.13),-298.32,-298.85,.7,.18,STEEL)
        p.box(x-.66,x+.66,-309.10,-304.34,112.21,113.75,FRAME)


def cavity():
    # Work in the selected published cabinet's world-coordinate editable file. Change just the rear of
    # the left routed recess to full cavity depth. Keep the right door and its original reveals.
    file=LOWER/'K01-Galley-Inset-A.blend'
    with bpy.data.libraries.load(str(file),link=False) as (_,dst): dst.objects=['part_00162']
    obj=dst.objects[0]; bpy.context.collection.objects.link(obj)
    for slot in obj.material_slots:
        slot.material=geo.material(slot.name.split('.')[0])
    cutter=geo.Part('Oven cavity routing die')
    cutter.box(-132.8,-70.88,-243.30,-195.,25.0,68.83,FRAME)
    die=emit(cutter)
    for layer,base_layer in zip(die.data.uv_layers,obj.data.uv_layers,strict=True):
        layer.name=base_layer.name
    mod=obj.modifiers.new('Left oven interior clearance','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=die
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(die,do_unlink=True)
    v,t=geo.geometry(obj); tree=BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
    def yhit(x,z): return float(tree.ray_cast((x,-150,z),(0,-1,0),180)[0].y)
    assert abs(yhit(-102,47)+243.30)<.02 and -210<yhit(-34,47)<-201,(yhit(-102,47),yhit(-34,47))
    return obj,(yhit(-102,47),yhit(-34,47))


def swing_checks():
    d=parts['B02 Insulated leaf, perimeter seal and handle'][1]
    # Seal is fixed; including it in the swing gives a conservative upper bound of the exterior leaf volume.
    p=np.array(d.v); pivot=np.array((-153.7,-196.45))
    sep=[];ip=[]
    for angle in np.linspace(0,88,89):
        a=math.radians(-angle); mat=np.array(((math.cos(a),-math.sin(a)),(math.sin(a),math.cos(a))))
        xy=(p[:,:2]-pivot)@mat.T+pivot
        # For each vertex in the longitudinal extent of the counter, retain actual x clearance to the rolled edge.
        fit=(xy[:,1]<=-183.23)&(xy[:,1]>=-308.33)
        if np.any(fit): sep.append(float(-151.72-xy[fit,0].max()))
        ip.append(float(xy[:,1].max()))
    f=parts['B05 Folding oven door, viewing glass and selector fascia'][1]; h=parts['B06 Oven door pull'][1]
    vv=np.asarray([*f.v,*h.v]); vv=vv[vv[:,2]<=72.54]
    yzpivot=np.array((-195.7,21.0)); depths=[];floors=[]
    for angle in np.linspace(0,87,88):
        a=math.radians(-angle); mat=np.array(((math.cos(a),-math.sin(a)),(math.sin(a),math.cos(a))))
        yz=(vv[:,1:]-yzpivot)@mat.T+yzpivot;depths.append(float(yz[:,0].max())); floors.append(float(yz[:,1].min()))
    assert min(sep)>.1 and min(floors)>12.,(min(sep),min(floors))
    return {'scope':'static closed display; planar swing study versus adjacent counter and deck only; not playable mechanics',
            'fridge':{'hingeXYcm':pivot.tolist(),'swingDeg':88,'minimumVertexClearanceToCounterXCm':round(min(sep),3),'maxAisleYCm':round(max(ip),3)},
            'oven':{'hingeYZcm':yzpivot.tolist(),'swingDeg':87,'maxAisleYCm':round(max(depths),3),'minZcm':round(min(floors),3)}}


def combined(host,objects):
    base=next((obj for obj in objects if obj.name==host),None)
    if not base:
        # Keep exactly the original first slot on each replaced component, as expected by the native section remapper.
        initial=geo.rows[host]['slots'][0]
        base=next(o for o in objects if initial in [m.name for m in o.data.materials])
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    bpy.context.view_layer.objects.active=base
    if len(objects)>1:bpy.ops.object.join()
    base.name=base.data.name=host
    used={face.material_index for face in base.data.polygons}
    for i in reversed(range(len(base.data.materials))):
        if i not in used: base.data.materials.pop(index=i)
    return base


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    previous=POCKET/'K01-Galley-Berth-Pocket-C.blend'; prior=json.loads((POCKET/'geometry.json').read_bytes())
    assert prior['blendSha256']==geo.digest(previous)
    bpy.ops.wm.open_mainfile(filepath=str(previous)); bpy.context.preferences.filepaths.save_version=0
    return_bridge=bpy.data.objects['C-Splash'];bpy.data.objects.remove(return_bridge,do_unlink=True)
    grouped={199:list(bpy.context.scene.objects)};body,proof=cavity();grouped[162]=[body]
    fridge();crockery();oven();stove();utensils();boards()
    fit=swing_checks();details={}
    for label,(i,part) in parts.items():
        obj=emit(part);grouped.setdefault(i,[]).append(obj)
        v,t=geo.geometry(obj);details[label]={'host':i,'triangles':len(t),'boundsShipCm':[v.min(0).round(3).tolist(),v.max(0).round(3).tolist()]}
    edit=OUT/'K01-Galley-Dining-B.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(edit))
    meshes=[combined(f'part_{i:05d}',grouped[i]) for i in sorted(grouped)]
    geo.OUT=OUT; assets=geo.export(meshes)
    for name,row in assets.items():
        assert len(set(row['slots']))==len(row['slots']) and set(row['sourceSlots'])<=set(row['slots']),(name,row['slots'],row['sourceSlots'])
        row['sha256']=geo.digest(OUT/'fbx'/(Path(row['asset']).name+'.fbx'))
        row['bindings']={GLASS:'/Game/Wayfarer/Materials/M_Glass_TwoSided'} if GLASS in row['slots'] else {}
    result={'design':'B - K-01 narrow refrigerator, ceramic hob and compact oven','assets':assets,'components':details,
            'blendSha256':geo.digest(edit),'inputs':{'fittedPocket':geo.digest(previous),'lowerCase':geo.digest(LOWER/'K01-Galley-Inset-A.blend')},
            'assemblyFit':{'floorZcm':1.7,'worktopZcm':108.19,'removedCumulativeComponents':['C-Splash','previous drink hardware','left dry door and its handle'],
                           'towerOuterShipBounds': [[-190.48,-286,1.73],[-152.02,-192.55,212]],'ovenBackAtCentreYcm':round(proof[0],4),'stockRightDoorRecessBackYcm':round(proof[1],4),
                           'ovenRacksAtZcm':[40.27,54.7],'unmodifiedSink':True,**fit},'installed':False}
    (OUT/'geometry.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('K01 GALLEY B',len(assets),sum(r['triangles'] for r in assets.values()),fit,flush=True)


if __name__=='__main__':main()

