"""Build C's inset-look serving warmer on the existing K-01 mess counter, in ship cm."""
from pathlib import Path
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mess_backwall_a2 as a2
from galley_dining_meal_b import TOP, emit, geo, lathe, path_tube, section

BASE = a2.OUT.parent
OUT = BASE.parent / "mess-warming-c/model"
STEEL, BRUSHED, MAT, SEAL = "mat_0002", "mat_0238", "mat_0241", "mat_0000"
IVORY, GRATIN = "mat_0130", "K01_Gratin"
LIGHT = "K01_WarmerIndicator"
DX, DY = 334., 240.
DISH_BASE = TOP + .42


def surround():
    p = geo.Part("Warm-01-stainless-crimp-and-heating-face")
    def ring(inset, height):
        return section(278.5+inset, 385.5-inset, 203.8+inset, 275.5-inset, 5.6-inset, TOP+height, 8)
    # The perimeter hides the retrofit deck joint at one end. The silicone
    # face meets it at the inner groove; nothing extends into the locker below.
    levels = [(0,.025), (0,.20), (.11,.32), (.29,.38), (1.55,.38),
              (1.72,.35), (1.81,.26), (1.96,.27), (2.13,.38), (2.27,.42)]
    p.loft([ring(d,h) for d,h in levels],BRUSHED,False,False,
           [BRUSHED,BRUSHED,STEEL,STEEL,BRUSHED,BRUSHED,SEAL,SEAL,MAT])
    p.face(p.loop(ring(2.27,.42)),MAT)
    p.face(p.loop(ring(0,.025))[::-1],BRUSHED)
    return p


def fiddle():
    p = geo.Part("Warm-02-left-and-rear-fiddle")
    # One bent tube wraps the rear outside corner, open towards the chair.
    z = TOP + 5.3
    xx, yy, rad = 381.4, 271.55, 5.1
    pts = [(xx,210.5,z),(xx,yy-rad,z)]
    pts += [(xx-rad+rad*math.cos(i*math.pi/16),
             yy-rad+rad*math.sin(i*math.pi/16),z) for i in range(1,9)]
    pts += [(284.4,yy,z)]
    path_tube(p,pts,.66,STEEL,14)
    for x,y in ((xx,210.5),(xx,247.),(xx-5.1,yy),(333.,yy),(284.4,yy)):
        lathe(p,x,y,[(1.30,TOP+.30),(1.35,TOP+.52),(1.30,TOP+.73),
                     (.70,TOP+.79),(.53,TOP+1.04),(.53,z)],BRUSHED,18)
    return p


def controls():
    p = geo.Part("Warm-03-thermostat-and-setpoint")
    x,y = 289.,213.
    lathe(p,x,y,[(3.48,TOP+.39),(3.50,TOP+.48),(3.32,TOP+.60),
                 (3.1,TOP+.60),(3.1,TOP+.65)],SEAL,40)
    rings=[]
    for r,h,flute in ((2.58,.55,0),(2.94,.75,.065),(3.0,1.04,.13),
                      (3.0,2.83,.13),(2.90,3.08,.06),(2.62,3.22,0)):
        rings.append([(x+(r+flute*math.cos(i*math.pi))*math.cos(i*math.tau/80),
                       y+(r+flute*math.cos(i*math.pi))*math.sin(i*math.tau/80),TOP+h) for i in range(80)])
    p.loft(rings,STEEL,False,True)
    # Clean top index and four fine stance marks on the dial's escutcheon.
    for i in range(4):
        a=math.radians(44+i*30)
        xi,yi=x+4.26*math.cos(a), y+4.26*math.sin(a)
        path_tube(p,[(xi-.43*math.cos(a),yi-.43*math.sin(a),TOP+.47),
                     (xi+.43*math.cos(a),yi+.43*math.sin(a),TOP+.47)],.105,STEEL,8)
    path_tube(p,[(289.75,213.82,TOP+3.23),(290.74,214.90,TOP+3.23)],.16,SEAL,10)
    lathe(p,296.,213.,[(.87,TOP+.41),(.87,TOP+.51),(.78,TOP+.59),(.64,TOP+.59)],BRUSHED,24)
    lathe(p,296.,213.,[(.63,TOP+.575),(.63,TOP+.60),(.56,TOP+.64)],LIGHT,24)
    return p


def oval(radius_x,radius_y,h,n=64):
    return [(DX+radius_x*math.cos(i*math.tau/n),DY+radius_y*math.sin(i*math.tau/n),
             DISH_BASE+h) for i in range(n)]


def dish():
    p = geo.Part("Warm-04-ovenware-shell-and-loop-handles")
    # An oval foot, sloped ovenware wall, curled lip and glazed inner face.
    levels = [(15.0,8.0,.03),(15.8,8.65,0),(16.1,8.85,.12),(16.1,8.85,.56),
              (17.3,9.95,.63),(18.85,11.2,1.12),(20.0,12.0,2.97),
              (20.64,12.48,4.92),(20.98,12.70,5.53),(20.92,12.67,5.90),
              (20.59,12.38,6.01),(20.18,12.04,5.96),(19.96,11.83,5.60),
              (19.45,11.46,4.23),(18.14,10.49,2.28),(16.,8.77,1.29)]
    p.loft([oval(*lev) for lev in levels],IVORY,False,True)
    for s in (-1,1):
        arc=[]
        for k in range(25):
            a=math.pi*k/24
            arc.append((DX+s*(18.96+6.15*math.sin(a)), DY+5.27*math.cos(a),
                        DISH_BASE+4.58+.54*math.sin(a)))
        path_tube(p,arc,1.03,IVORY,14)
    return p


def supper():
    p = geo.Part("Warm-05-baked-potato-gratin")
    # The colour photograph sits continuously across the shallow folds of this
    # single baked crust as well as its browned edge.
    rings=[]
    for t in [1.005]+[i/13 for i in range(13,0,-1)]+[.025]:
        pts=[]
        for i in range(72):
            a=i*math.tau/72
            scallop = 1+.006*math.sin(7*a+.4)+.004*math.sin(11*a-1.2)
            x,y=18.90*t*math.cos(a)*scallop,11.12*t*math.sin(a)*scallop
            edge = max(0., 1-t*t)
            relief = (.24*math.sin(.65*x+.26*y)+.20*math.sin(.76*y-.11*x)+
                      .12*math.cos(.63*x-.55*y))*(.25+.75*edge)
            h = 2.61 if t>1. else 4.72+1.58*edge**.47+relief
            pts.append((DX+x,DY+y,DISH_BASE+h))
        rings.append(pts)
    p.loft(rings,GRATIN,False,True)
    return p


def food_uv(obj):
    # UV0 spans the complete oval, with a margin inside 0..1 on both axes.
    layer=obj.data.uv_layers[0]
    for f in obj.data.polygons:
        if len(f.vertices)==4:
            f.use_smooth=True
        for li in f.loop_indices:
            co=obj.data.vertices[obj.data.loops[li].vertex_index].co
            uv=((co.x-DX)/38.55+.5,(co.y+DY)/22.72+.5)
            assert min(uv)>=0. and max(uv)<=1.
            layer.data[li].uv=uv


def hot_surface_ink():
    p=geo.Part("Warm-06-hot-surface-print")
    # +Y runs away from the diner. The small base stroke sits at the near
    # edge; three S-shaped strokes ascend towards the rear of the cabinet.
    def print_stroke(points, width):
        coords=np.array(points,dtype=float)
        r=width/2.
        ts=np.array([coords[min(i+1,len(coords)-1)]-coords[max(0,i-1)] for i in range(len(coords))])
        ts/=np.linalg.norm(ts,axis=1)[:,None]
        ns=np.stack((-ts[:,1],ts[:,0]),axis=1)
        left=coords+r*ns
        right=coords-r*ns
        outline=list(left)
        for i in range(1,7):
            a=math.pi*i/6.
            outline.append(coords[-1]+r*(ns[-1]*math.cos(a)+ts[-1]*math.sin(a)))
        outline.extend(right[-2::-1])
        for i in range(1,6):
            a=math.pi*i/6.
            outline.append(coords[0]+r*(-ns[0]*math.cos(a)-ts[0]*math.sin(a)))
        # Three hundredths of a centimetre above the polyurethane avoids
        # coincident surfaces without making the stencil look embossed.
        p.loft([[(x,y,TOP+h) for x,y in outline] for h in (.44,.45)],IVORY,False,True)

    print_stroke([(305.46,210.76),(310.54,210.76)],.49)
    for x in (306.34,308.0,309.66):
        print_stroke([(x+.41*math.sin(2*math.pi*t-.13),211.90+3.50*t)
                      for t in np.linspace(0.,1.,15)],.47)
    return p


def grey(blend):
    from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    s=bpy.context.scene
    for ob in list(s.objects):
        if ob.name==a2.WALL:
            bpy.data.objects.remove(ob,do_unlink=True)
            continue
        ob.matrix_world = Matrix.Scale(.01,4) @ ob.matrix_world
    for mat in bpy.data.materials:
        mat.use_nodes=True
        bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        c={MAT:.19, SEAL:.072, LIGHT:.24, STEEL:.54, BRUSHED:.43, IVORY:.67,
           GRATIN:.47}.get(mat.name,.45)
        bs.inputs["Base Color"].default_value=(c,c,c,1)
        bs.inputs["Roughness"].default_value=.46
        bs.inputs["Metallic"].default_value=.55 if mat.name in (STEEL,BRUSHED) else 0.
    s.world=bpy.data.worlds.new("Neutral studio");s.world.use_nodes=True
    next(n for n in s.world.node_tree.nodes if n.type=="BACKGROUND").inputs[0].default_value=(.34,.34,.34,1)
    s.view_settings.exposure=-1.25
    s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=7
    s.cycles.use_denoising=True
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=880,550,100
    s.render.threads_mode="FIXED";s.render.threads=6
    target=Vector((3.325,-2.397,.89))
    camera=bpy.data.objects.new("Review camera",bpy.data.cameras.new("Orthographic"))
    s.collection.objects.link(camera);s.camera=camera
    camera.data.type="ORTHO";camera.data.ortho_scale=1.30;camera.data.clip_start=.001
    for vec,power,size in (((-.60,.45,.75),40,.65),((.55,.24,.33),24,.6),((.21,-.55,.55),48,.54)):
        ld=bpy.data.lights.new("Broad source","AREA");ld.energy=power;ld.size=size
        l=bpy.data.objects.new(ld.name,ld);s.collection.objects.link(l);l.location=target+Vector(vec)
        l.rotation_euler=(-Vector(vec)).to_track_quat("-Z","Y").to_euler()
    folder=OUT.parent/"grey";folder.mkdir(exist_ok=True)
    for name,vec in (("chair-side",(-.58,.94,.62)),("top",(0,.03,1.40))):
        camera.location=target+Vector(vec);camera.rotation_euler=(-Vector(vec)).to_track_quat("-Z","Y").to_euler()
        s.render.filepath=str(folder/(name+".png"));bpy.ops.render.render(write_still=True)


def main(hot_icon=False):
    global OUT
    c_model=OUT
    if hot_icon:
        OUT=c_model.parent/"hot-icon/model"
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    baseline=json.loads((BASE/"native-reopen.json").read_bytes())[a2.WALL]
    wall_row=geo.rows[a2.WALL]
    wall_row["slots"]=[slot for slot,path in baseline["materials"]]
    wall_row["triangles"]=sum(baseline["lods"][0]["counts"])
    wall=a2.make_wall()
    parts=[emit(f()) for f in (surround,fiddle,dish,supper,controls)]
    food_uv(parts[3])
    if hot_icon:
        ink=emit(hot_surface_ink())
        ink_name=ink.name
        parts.append(ink)
    for ob in parts:
        for uv,base in zip(ob.data.uv_layers,wall.data.uv_layers,strict=True):uv.name=base.name
    editable=OUT/"K01-Mess-Warming-C.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    groups={}
    for ob in parts:
        v,f=geo.geometry(ob)
        groups[ob.name]={"boundsShipCm":[v.min(0).round(3).tolist(),v.max(0).round(3).tolist()],"triangles":len(f)}
        assert np.all(v.min(0)>=[278.,203.,TOP-.001]) and np.all(v.max(0)<=[386.,276.,TOP+11.])
    tray_min=groups[parts[0].name]["boundsShipCm"][0][0]
    clipboard_gap=tray_min-geo.rows["part_00193"]["boundsMax"][0]
    assert clipboard_gap>15.
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [wall,*parts]:ob.select_set(True)
    bpy.context.view_layer.objects.active=wall;bpy.ops.object.join()
    geo.OUT=OUT
    assets=geo.export([wall]);row=assets[a2.WALL]
    row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    row["bindings"]={ink:"/Game/Wayfarer/K01MessA2/M_"+ink for ink,*_ in a2.PHOTOS}
    row["bindings"][GRATIN]="/Game/Wayfarer/K01MessWarming/M_K01_Gratin"
    row["bindings"][LIGHT]="/Game/Wayfarer/Materials/Instances/MI_mat_0000"
    rel=row["asset"].replace("/Game/","Content/")+".uasset"
    row["sourceUassetSha256"]=json.loads((BASE/"native-ready.json").read_bytes())[rel]
    assert row["slots"][:len(wall_row["slots"])]==wall_row["slots"]
    if hot_icon:
        old=json.loads((c_model/"geometry.json").read_bytes())["assets"][a2.WALL]
        assert old["slots"]==row["slots"] and old["bindings"]==row["bindings"]
        assert old["triangles"]+groups[ink_name]["triangles"]==row["triangles"]
        row["sourceTriangles"]=old["triangles"]
        row["sourceSlots"]=old["slots"]
        row["sourceUassetSha256"]=json.loads((c_model.parent/"indicator-r1/native-ready.json").read_bytes())[rel]
    report=dict(design="C low fiddle and integral warmer, oven dish and mechanical control",
                assets=assets,groups=groups,removed="A2 thermos, grip, socket and feet",
                clipboardGapCm=round(clipboard_gap,2),thermostatShipCm=[289,213,87.16],
                indicatorShipCm=[296,213,87.39],indicatorRadiusCm=.63,
                editableScene=editable.name,blendSha256=geo.digest(editable),desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("WARM-C geometry",row["triangles"],row["sha256"],flush=True)
    if not hot_icon:
        grey(editable)


if __name__=="__main__":
    main("--hot-icon" in sys.argv)
