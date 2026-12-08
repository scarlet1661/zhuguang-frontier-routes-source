"""Closed galley front A, inset into a common face frame. All dimensions are ship cm."""
from pathlib import Path
import json
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from GalleyCounterDoors.doors_c import DRY, WET, PAINT, ROOT, trace
from GalleyCounterDoors.right_pulls import OUT as PULL_SOURCE, FACE as OLD_FACE, HEIGHT, PITCH
from GalleyCounterDoors.sheet import Skin
from forms import STEEL, material, ring_rect, mesh_object, joined, rod

OUT = ROOT / 'inset-a'
MODEL = OUT / 'K01-Galley-Inset-A.blend'
JAMB = -194.97
LAND = JAMB - .10
FIELD_DROP = .16
EDGE_GAP = .36
LEAVES = ((DRY, 'part_01335', -136., -67.), (WET, 'part_01334', -66.6, 8.))
Z0, Z1 = 21., 87.9
PIN_INSET = 1.92
PIN_DEPTH = 1.05


def new_skin(name, finish):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material(finish))
    mesh.uv_layers.new(name='UVMap')
    mesh.uv_layers.new(name='SurfaceUV')
    shell = Skin(obj, (0, 2))
    shell.uv_matrix = [np.array(((.06, 0.), (0., .06), (0., 0.))) for _ in shell.layers]
    return obj, shell


def sample_outline(x0, x1, z0, z1, radius, splits=()):
    contour = ring_rect((x0+x1)/2, (z0+z1)/2, (x1-x0)/2, (z1-z0)/2, radius, 7)
    result = []
    for (x,z),(nx,nz) in zip(contour, contour[1:]+contour[:1]):
        result.append((x,z))
        if abs(z-nz)<1e-7 and abs(nx-x)>8:
            result.extend((a,z) for a in sorted(splits,reverse=nx<x) if min(x,nx)<a<max(x,nx))
    return result


def verts(shell, points, depth):
    return [shell.bm.verts.new((x, -depth(x), z)) for x,z in points]


def original_outline(x0, x1, inset, splits):
    return sample_outline(x0+inset, x1-inset, Z0+inset, Z1-inset, 1.15-inset, splits)


def door(name, x0, x1, *, perimeter=original_outline, face_edge=(.16,.055)):
    obj, shell = new_skin(name, PAINT)
    # The joggle runs into the original mounting land, on both pressed skins.
    centre = x1-9.1
    splits = [centre+d for d in (-.52,-.32,0.,.32,.52)]
    def depth(x):
        t = min(1., max(0., (x-splits[0])/(splits[-1]-splits[0])))
        return LAND-FIELD_DROP*(1.-t*t*(3.-2.*t))
    def outline(inset, setback):
        coords = perimeter(x0, x1, inset, splits)
        vs = verts(shell,coords,lambda x:depth(x)-setback)
        return vs, {s:[v for (x,z),v in zip(coords,vs) if abs(x-s)<1e-6] for s in splits}
    def face(rim, stations, setback):
        bores = []
        for z in (HEIGHT-PITCH/2, HEIGHT+PITCH/2):
            ring=[(x1-4.5+.275*math.cos(a*math.tau/24), z+.275*math.sin(a*math.tau/24)) for a in range(24)]
            bores.append(verts(shell,ring,lambda x:depth(x)-setback))
        assert all(len(p)==2 for p in stations.values())
        shell.fill([rim,*bores], extra=[tuple(p) for p in stations.values()])
        return bores
    # A thin steel sheet turns in at the perimeter. The middle of the panel is hollow at the rear.
    sections=[(face_edge[0],0.),(face_edge[1],.045),(0.,.15),(0.,1.16),(.16,1.16),(.16,.21),(.21,.16)]
    rim, stops = outline(*sections[0])
    front_holes = face(rim,stops,0.)
    for inset,setback in sections[1:]:
        next_rim, stops = outline(inset,setback)
        shell.bridge(rim,next_rim,False)
        rim = next_rim
    back_holes = face(rim,stops,.16)
    for front,back in zip(front_holes,back_holes):
        shell.bridge(front,back,False)
    shell.finish()
    return obj


def frame():
    # Mounting angle inside the real cabinet opening. Its outer perimeter is buried.
    obj,shell = new_skin('part_00170', 'mat_0000')
    def section(inset, setback):
        outer = sample_outline(-137.8+inset,9.8-inset,Z0-1.12+inset,Z1+1.02-inset,1.5-inset)
        hole = sample_outline(-136.-EDGE_GAP-inset,8.+EDGE_GAP+inset,
                              Z0-EDGE_GAP-inset,Z1+EDGE_GAP+inset,1.15+EDGE_GAP+inset)
        return [verts(shell,q,lambda x:JAMB-1.30-setback) for q in (outer,hole)]
    old = None
    for inset,y in ((.085,0.),(.025,.035),(0.,.095),(0.,2.25),(.08,2.32)):
        cur=section(inset,y)
        if old is None or y==2.32:
            shell.fill(cur)
        if old:
            for first,second in zip(old,cur):
                shell.bridge(first,second,False)
        old=cur
    shell.finish()
    return obj


def seated_in_carcass(assembly):
    """Use the original raked cabinet face, including its two stock side bends."""
    source=ROOT.parent/'fixed-a/fit-r2/K01-Galley-Fixed-Tap-A.blend'
    body=bpy.data.objects.get('part_00162')
    if body is None:
        with bpy.data.libraries.load(str(source),link=False) as (_,dst):
            dst.objects=['part_00162']
        body=dst.objects[0]
        bpy.context.collection.objects.link(body)
    ray=(0,-1,0)
    y_low=trace(body,(-95,-150,22.),ray)[1]
    y_high=trace(body,(-95,-150,85.),ray)[1]
    slope=(y_high-y_low)/63.
    y_mid=y_low+(55.-22.)*slope
    assert .018<slope<.022
    fit=(Matrix.Translation((0.,-y_mid,55.)) @ Matrix.Rotation(math.atan(slope),4,'X')
         @ Matrix.Translation((0.,JAMB,-55.)))
    # Carry the paint around the physical folded shell. Stop at the plinth and
    # counter rings; a normal-direction cutoff would leave teeth around the bends.
    face_mat=material(PAINT)
    body.data.materials.append(face_mat)
    paint=len(body.data.materials)-1
    for polygon in body.data.polygons:
        zs=[body.data.vertices[i].co.z for i in polygon.vertices]
        if min(zs)>12.99 and max(zs)-min(zs)>1. and any(abs(z-89.)<.01 for z in zs):
            polygon.material_index=paint
    rings=[]
    for flare,y in ((.10,JAMB+2.),(.10,JAMB+.006),(.025,JAMB-.055),(0.,JAMB-.12),(0.,JAMB-8.)):
        points=sample_outline(-136.-EDGE_GAP-flare,8.+EDGE_GAP+flare,
                              Z0-EDGE_GAP-flare,Z1+EDGE_GAP+flare,1.15+EDGE_GAP+flare)
        rings.append([(x,y,z) for x,z in points])
    pocket=mesh_object('Workshop routing die',rings,material('mat_0000'),False)
    for obj in [*assembly,pocket]:
        obj.data.transform(fit)
        obj.data.update()
    bpy.context.view_layer.update()
    modifier=body.modifiers.new('Double door rebate','BOOLEAN')
    modifier.operation='DIFFERENCE'
    modifier.solver='EXACT'
    modifier.object=pocket
    bpy.context.view_layer.objects.active=body
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(pocket,do_unlink=True)
    bpy.context.view_layer.update()
    # Directly compare the finished leaf to the adjacent, continuous stock body
    # outside the opening, at the same physical height on three horizontal lines.
    offsets=[]
    for z in (28.,55.,80.):
        ref=trace(body,(-138.,-150.,z),ray)[1]
        for key,x in ((DRY,-73.),(WET,2.)):
            at=trace(bpy.data.objects[key],(x,-150.,z),ray)[1]
            assert .090<ref-at<.11,(key,z,ref,at)
            offsets.append(round((ref-at)*10,2))
        back=trace(body,(-96.,-150.,z),ray)[1]
        assert 7.9<ref-back<8.1,(z,ref,back)
    # Above the opening the original sloping shoulder must be the first surface.
    # A larger return can pierce this slope and draw a false horizontal slot.
    for x in (-133.,-95.,-65.,-22.,5.):
        for z in (89.4,90.5,92.2,93.0):
            first=trace(body,(x,-150.,z),ray)[1]
            for part in assembly:
                hit=trace(part,(x,-150.,z),ray)
                assert hit is None or hit[1]<first-.02,(part.name,x,z,first,hit)
    return dict(fascia_slope_degrees=round(math.degrees(math.atan(slope)),3),
                prior_stud_land_mm_proud_of_stock_body_at_midheight=round(10*(OLD_FACE-y_mid),2),
                left_and_right_inset_mm_at_28_55_80_cm=offsets,
                opening_source='part_00162 stock front, original outer bends and worktop')


def block(name,lo,hi,finish,r=.10):
    x0,y0,z0=lo
    x1,y1,z1=hi
    r=min(r,(x1-x0)*.42,(z1-z0)*.42)
    path=ring_rect((x0+x1)/2,(z0+z1)/2,(x1-x0)/2,(z1-z0)/2,r,4)
    return mesh_object(name,[[(x,y,z) for x,z in path] for y in (y0,y1)],material(finish),False)


def behind_hinge(name,x0,z):
    # A compact lift-off butt hinge has a fixed rear angle, a cranked moving leaf and a captive pin.
    axis = x0+PIN_INSET
    py=LAND-PIN_DEPTH
    bits=[block('Jamb mounting flange',(x0-.63,LAND-4.20,z-2.4),(x0+1.61,LAND-3.96,z+2.4),STEEL),
          block('Jamb return',(x0+1.35,LAND-4.04,z-2.38),(x0+1.59,py,z+2.38),STEEL),
          block('Inside mounting leaf',(axis+1.35,LAND-.61,z-2.34),(axis+4.25,LAND-.32,z+2.34),STEEL),
          block('Offset moving leaf',(axis+1.32,py-.11,z-1.13),(axis+1.57,LAND-.40,z+1.13),STEEL),
          block('Moving knuckle tongue',(axis,py-.13,z-1.12),(axis+1.52,py+.11,z+1.12),STEEL)]
    for a,b in ((-2.45,-1.25),(-1.14,1.14),(1.25,2.45)):
        # Hollow rolled knuckles with a separate pin through the intervening gaps.
        ring=[i*math.tau/24 for i in range(24)]
        layers=[[(axis+r*math.cos(t),py+r*math.sin(t),z+h) for t in ring]
                for r,h in ((.39,a),(.39,b),(.22,b),(.22,a))]
        barrel=mesh_object('Rolled knuckle',layers+[layers[0]],material(STEEL),False,False)
        bm=bmesh.new();bm.from_mesh(barrel.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(barrel.data);bm.free()
        bits.append(barrel)
    bits.append(rod('Captive pin',[(axis,py,z-2.51),(axis,py,z+2.51)],.195,material(STEEL),20))
    obj=joined(bits,STEEL)
    obj.name=obj.data.name=name
    return obj


def build():
    bpy.ops.wm.open_mainfile(filepath=str(PULL_SOURCE/'K01-Galley-Right-Pulls.blend'))
    bpy.context.preferences.filepaths.save_version=0
    old_skin=bpy.data.objects[DRY]
    previous=trace(old_skin,(-103.,-170.,77.),(0,-1,0))[1]
    previous_frame=trace(bpy.data.objects['part_00170'],(-62.,-170.,56.),(0,-1,0))[1]
    assert abs(previous-OLD_FACE)<.01 and abs(previous_frame-JAMB)<.01
    replaced=[168,169,170,171,202,203,*range(1336,1340),*range(1385,1389),*range(1393,1397),*range(1418,1422)]
    for n in replaced:
        ob=bpy.data.objects.get(f'part_{n:05d}')
        if ob:
            bpy.data.objects.remove(ob,do_unlink=True)
    fixed=frame()
    # The recessed centre post also gives the right-hand hinges a jamb behind the centre reveal.
    rear=[block('Centre jamb',(-68.35,LAND-5.30,Z0-.9),(-64.9,LAND-4.05,Z1+.9),'mat_0000'),
          block('Left jamb return',(-137.35,LAND-4.14,Z0-1.),(-136.46,JAMB-2.20,Z1+1.),'mat_0000')]
    for lo,hi in ((Z0-1.2,Z0-.45),(Z1+.45,Z1+1.2)):
        rear.append(block('Centre jamb end',(-68.35,LAND-4.2,lo),(-64.9,JAMB-2.2,hi),'mat_0000'))
    for xf in (-67.,8.):
        rear.append(block('Stop keeper',(xf-2.35,LAND-4.20,Z0-1.1),(xf-.56,LAND-3.84,Z0+3.5),'mat_0000'))
        rear.append(block('Keeper return',(xf-2.35,LAND-4.18,Z0-1.1),(xf-.56,JAMB-2.20,Z0-.5),'mat_0000'))
    post=joined(rear,'mat_0000')
    post.name=post.data.name='part_00168'
    stop_names=('part_00202','part_00203')
    hinge_names=(('part_01420','part_01421'),('part_01418','part_01419'))
    checks={}
    for i,(name,pull_name,x0,x1) in enumerate(LEAVES):
        panel=door(name,x0,x1)
        pull=bpy.data.objects[pull_name]
        for v in pull.data.vertices:
            v.co.y+=OLD_FACE-LAND
        pull.data.update()
        stop=block(stop_names[i],(x1-2.2,LAND-4.06,Z0+2.),(x1-.75,LAND-.31,Z0+3.45),'mat_0018',.25)
        stop.name=stop_names[i]
        hinges=[behind_hinge(label,x0,z) for label,z in zip(hinge_names[i],(35.5,74.5))]
        bpy.context.view_layer.update()
        face=trace(panel,(x1-5.9,-160.,60.),(0,-1,0))[1]
        field=trace(panel,((x0+x1)/2,-160.,60.),(0,-1,0))[1]
        assert abs(face-LAND)<.003 and abs(field-(LAND-FIELD_DROP))<.003
        for z in (HEIGHT-PITCH/2,HEIGHT+PITCH/2):
            assert trace(panel,(x1-4.5,-160.,z),(0,-1,0)) is None
            assert trace(pull,(x1-4.5,LAND-.6,z),(0,1,0))
        for dx in (x0+1.92,x0+3.,x0+5.):
            for z in (35.5,74.5):
                ray=(dx,-160.,z); direction=(0,-1,0)
                skin_hit=trace(panel,ray,direction)
                assert skin_hit
                for h in hinges:
                    hhit=trace(h,ray,direction)
                    assert not hhit or hhit[1]<skin_hit[1]-.12
        for x in np.linspace(x0+6,x1-12,11):
            for z in (32.,44.,56.,68.,80.):
                hit=trace(panel,(float(x),-160.,z),(0,-1,0))
                assert hit and abs(hit[1]-field)<.004
        checks[name]=dict(face_mm_behind_frame=round(10*(JAMB-face),2),
                          field_mm_behind_frame=round(10*(JAMB-field),2),
                          right_handle_stud_pitch_mm=164,outer_field_probes=55)
    assert all(bpy.data.objects.get(f'part_{n:05d}') is None for n in range(1336,1340))
    assert not trace(fixed,(-66.8,-160.,60.),(0,-1,0))
    assert trace(post,(-66.8,-160.,60.),(0,-1,0))
    # Worst lateral reach of the front corner rotating about the concealed pin.
    # This is a jamb-edge clearance check, not an opening animation.
    outward=math.hypot(PIN_INSET,PIN_DEPTH)-PIN_INSET
    assert EDGE_GAP-outward > .08
    for ob in [fixed]+[bpy.data.objects[k[0]] for k in LEAVES]:
        ob.data.calc_loop_triangles()
        assert min(t.area for t in ob.data.loop_triangles)>1.e-8
    attachment_ids=[168,169,170,171,202,203,1334,1335,1418,1419,1420,1421]
    carcass_fit=seated_in_carcass([bpy.data.objects[f'part_{n:05d}'] for n in attachment_ids])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'fit.json').write_text(json.dumps(dict(scope='closed isolated Blender assembly; ship cm',
        previous_mesh_land_mm_proud_of_frame=round(10*(previous-previous_frame),2),
        leaves=checks,carcass=carcass_fit,center_reveal_mm=4,perimeter_clearance_mm=EDGE_GAP*10,
        hinges='four concealed two-leaf hinges, fixed flanges behind the front',
        minimum_hinge_edge_lateral_margin_mm=round((EDGE_GAP-outward)*10,2),removed_louver_count=4),
        indent=2),encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL))
    print('INSET A closed fit',checks,flush=True)


if __name__=='__main__':
    build()
