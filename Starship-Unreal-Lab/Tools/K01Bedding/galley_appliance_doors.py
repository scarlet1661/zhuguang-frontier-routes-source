"""Articulated galley B. Author in K-01 ship centimetres and retain the original actor origins."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import galley_dining_b as kitchen
import sliding_fronts as geo
from galley_dining_b_finish import connected_faces

BASE = geo.STUDY / "galley-dining-b"
OUT = BASE / "open-doors/model"
SOURCE = BASE / "galley/model/K01-Galley-Dining-B.blend"
MILK, ENAMEL, RAIL, INOX, BIN, TINT = "mat_0130","mat_0001","mat_0233","mat_0002","mat_0018","mat_0031"
HINGES = {"part_01335":([-153.7,-196.45,46.4],[0,0,1],-88),
          "part_00171":([-101.7,-195.70,21.0],[1,0,0],-87)}


def prefix(label):
    return next(obj for obj in bpy.context.scene.objects if obj.name.startswith(label+" "))


def trim(obj, indices):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in indices],context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def remove_filler(tower):
    matches=[]
    for ids,faces in connected_faces(tower.data):
        v = np.array([tower.data.vertices[i].co[:] for i in ids])*geo.MIRROR
        if np.allclose(v.min(0), [-189.01,-284.8,45.55],atol=.01) and np.allclose(v.max(0),[-153.49,-199.28,151.8],atol=.01):
            matches.append(ids)
    assert len(matches)==1
    trim(tower,set(matches[0]))


def oven_fascia():
    leaf=prefix("B05")
    fascia=leaf.copy()
    fascia.data=leaf.data.copy()
    bpy.context.scene.collection.objects.link(fascia)
    low={v.index for v in leaf.data.vertices if v.co.z < 72.5}
    high=set(range(len(leaf.data.vertices)))-low
    assert low and high and not any(set(f.vertices)&low and set(f.vertices)&high for f in leaf.data.polygons)
    trim(leaf,high)
    trim(fascia,low)
    leaf.name="Door O1 enamel frame and double-skin glazing"
    fascia.name="Fixed O2 selector fascia and controls"
    return leaf,fascia


def chilled_liner():
    p=geo.Part("Fixed F1 pressed insulated liner")
    # Front flange fits inside the unchanged structural jamb. The continuous thermoformed skin
    # curves from jamb to side, then into the rear wall with a wider drawn internal radius.
    profiles=[(-188.99,-153.53,45.7,151.74,1.68,-199.56),
              (-187.75,-154.75,47.55,149.85,1.65,-199.64),
              (-187.75,-154.75,47.55,149.85,1.65,-259.8),
              (-187.48,-155.02,47.82,149.58,2.15,-261.6),
              (-186.69,-155.81,48.61,148.79,2.5,-263.15),
              (-185.66,-156.84,49.64,147.76,2.55,-263.92)]
    p.loft([kitchen.section(*row) for row in profiles],MILK,False)
    p.slab((-185.70,-156.80,49.57,147.80),-263.94,-265.46,2.57,.07,MILK)
    # The return-air plenum is above the top shelf, with rolled horizontal bars over the dark inlet.
    p.slab((-180.3,-161.8,136.6,144.5),-263.28,-264.03,1.37,.3,RAIL)
    for z in (138.07,140.10,142.13):
        p.slab((-178.62,-163.46,z,z+.60),-262.93,-263.44,.25,.11,ENAMEL)
    for z in (84.2,116.2):
        # Separate real shelf with a rounded nosing; side runners support the shelf from below.
        kitchen.plate(p,(-187.45,-155.05,-261.98,-216.84),.84,z-.66,z,ENAMEL)
        p.slab((-187.33,-155.17,z-1.28,z+.54),-216.62,-217.72,.60,.21,INOX)
        for x0,x1 in ((-187.76,-185.83),(-156.67,-154.74)):
            p.slab((x0,x1,z-1.72,z-.65),-218.15,-260.1,.49,.22,MILK)
    # Bottom produce bin has an open top, sloping interior and a recessed finger lip.
    outer=(-185.38,-157.12,-257.6,-218.2)
    pr=[]
    for x,y,z in ((1.75,1.85,47.58),(1.47,1.51,48.18),(0,0,61.90),(0,0,62.46),
                  (.92,.94,62.72),(1.34,1.36,62.21),(2.45,2.55,49.29)):
        x0,x1,y0,y1=outer
        pr.append([(a,b,z) for a,b in geo.ring(x0+x,x1-x,y0+y,y1-y,1.46,5)])
    p.loft(pr,BIN,False,True)
    p.slab((-177.40,-165.,59.69,61.05),-218.0,-218.82,.49,.23,RAIL)
    return kitchen.emit(p)


def door_racks():
    p=geo.Part("Door F3 insulated inner skin and two dished racks")
    p.slab((-186.04,-156.26,48.05,149.31),-198.76,-200.32,2.31,.67,MILK)
    # Both shelves stop short of the free side, which sweeps close to the folded tower return.
    for z,height in ((63.0,12.1),(101.6,8.4)):
        kitchen.plate(p,(-183.35,-158.60,-211.67,-200.06),1.14,z,z+.84,ENAMEL)
        for x0,x1 in ((-183.36,-182.46),(-159.49,-158.59)):
            # Taller at the rear where the bin clips into the door liner.
            q=[(-200.02,z+.45),(-200.02,z+height+3.03),(-201.45,z+height+3.03),
               (-203.85,z+height+.51),(-210.44,z+height-1.1),(-211.58,z+height-2.1),(-211.58,z+.45)]
            p.loft([[(x,y,h) for y,h in q] for x in (x0,x1)],ENAMEL,False,True)
        p.slab((-182.83,-159.11,z+.52,z+2.83),-211.0,-211.61,.53,.18,ENAMEL)
        kitchen.rod(p,[(-182.93,-205.44,z+height),(-182.93,-209.94,z+height-.78),
                       (-182.51,-211.26,z+height-1.05),(-181.95,-211.50,z+height-1.05),
                       (-160.01,-211.50,z+height-1.05),(-159.45,-211.26,z+height-1.05),
                       (-159.03,-209.94,z+height-.78),(-159.03,-205.44,z+height)],.36,INOX)
    return kitchen.emit(p)


def cold_items():
    food=geo.Part("Fixed F2 sealed meal tin and reusable chilled jars")
    # Leave most of both shelves free. Matte snap lid overhangs its tub with clips at the ends.
    kitchen.plate(food,(-184.,-166.5,-240.4,-221.9),1.48,84.21,90.76,TINT)
    kitchen.plate(food,(-184.36,-166.14,-240.76,-221.54),1.60,90.75,92.31,ENAMEL)
    for x in (-184.20,-166.30):
        food.slab((x-.47,x+.47,88.98,91.82),-228.76,-233.76,.43,.16,RAIL)
    x,y,z=-165.60,-227.1,116.21
    kitchen.lathe(food,x,y,[(3.12,z),(3.76,z+.48),(3.87,z+.9),(3.87,z+11.14),
                            (3.72,z+12.01),(2.52,z+13.15),(2.32,z+13.51),(2.32,z+14.32)],ENAMEL,40)
    kitchen.lathe(food,x,y,[(2.26,z+14.27),(2.55,z+14.43),(2.55,z+15.72),(2.31,z+15.91)],RAIL,40)
    bottle=geo.Part("Door F4 returnable bottle")
    x,y,z=-175.75,-206.10,63.86
    kitchen.lathe(bottle,x,y,[(2.91,z),(3.40,z+.31),(3.54,z+.65),(3.54,z+12.58),
                              (3.34,z+13.31),(2.15,z+14.74),(1.84,z+15.08),(1.84,z+16.81)],TINT,40)
    kitchen.lathe(bottle,x,y,[(1.83,z+16.66),(2.16,z+16.92),(2.16,z+18.05),(1.93,z+18.27)],INOX,40)
    return kitchen.emit(food), kitchen.emit(bottle)


def soup(objects):
    points=[];faces=[]
    for obj in objects:
        v,f=geo.geometry(obj)
        offset=len(points);points.extend(v)
        faces.extend(tuple(i+offset for i in t) for t in f)
    return np.asarray(points),faces


def rotated(points, hinge, deg):
    pivot,axis,_=hinge
    axis=np.array(axis); source=points-np.asarray(pivot);a=math.radians(deg)
    return np.asarray(pivot)+source*math.cos(a)+np.cross(axis,source)*math.sin(a)+np.outer(source@axis,axis)*(1-math.cos(a))


def sweep(movers, fixtures):
    targets={}
    for name,objects in fixtures.items():
        v,f=soup(objects);targets[name]=BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
    result={}
    for name,objects in movers.items():
        v,f=soup(objects); hinge=HINGES[name]; samples=[]
        for deg in range(abs(hinge[2])+1):
            posed=rotated(v,hinge,-deg)
            tree=BVHTree.FromPolygons(posed.tolist(),f,all_triangles=True)
            samples.append({key:len(tree.overlap(fixed)) for key,fixed in targets.items()})
        result[name]={"samplesIncludingEndpoints":len(samples),
                      "maxIntersectionPairs":{key:max(row[key] for row in samples) for key in targets}}
    return result


def rearrange_slots(obj, preferred):
    mesh=obj.data
    former=list(mesh.materials)
    used=[former[f.material_index].name for f in mesh.polygons]
    names=list(dict.fromkeys([*(n for n in preferred if n in used),*used]))
    mesh.materials.clear()
    for n in names: mesh.materials.append(geo.material(n))
    lut={n:i for i,n in enumerate(names)}
    for poly,name in zip(mesh.polygons,used,strict=True):poly.material_index=lut[name]


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    prior=json.loads((BASE/'galley/model/geometry.json').read_bytes())
    stock=json.loads((BASE/'native-reopen.json').read_bytes())
    assert geo.digest(SOURCE)==prior['blendSha256']
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.preferences.filepaths.save_version=0
    tower=prefix("B01"); remove_filler(tower)
    leaf,fascia=oven_fascia()
    old=[bpy.data.objects[n] for n in ('part_00199','C-Pocket','C-Book','C-Foot')]
    hot=[bpy.data.objects['part_00162'],prefix("B07"),fascia]
    liner=chilled_liner();racks=door_racks();food,bottle=cold_items()
    cold=[*old,tower,liner,food]
    fridge=[prefix("B02"),racks,bottle]
    oven=[leaf,prefix("B06")]
    owned={"part_00162":hot,"part_00171":oven,"part_00199":cold,"part_01335":fridge}
    owners={o.name:k for k,items in owned.items() for o in items}
    keep={o for items in owned.values() for o in items}
    for o in list(bpy.context.scene.objects):
        if o not in keep:bpy.data.objects.remove(o,do_unlink=True)
    swept=sweep({"part_01335":fridge,"part_00171":oven},{"fridgeCase":[tower],"coldStorage":[liner,food],"ovenCabinet":hot})
    report={"hingesShipCm":HINGES,"objectToActor":owners,"sweep":swept}
    print("SWEEP",json.dumps(swept),flush=True)
    b=OUT/'K01-Galley-operable-doors.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(b))
    combined=[]
    for key,objects in owned.items():
        bpy.ops.object.select_all(action='DESELECT')
        names=[uv.name for uv in objects[0].data.uv_layers]
        assert len(names)==2
        for obj in objects:
            for uv,name in zip(obj.data.uv_layers,names,strict=True):uv.name=name
            obj.select_set(True)
        base=objects[0];bpy.context.view_layer.objects.active=base
        bpy.ops.object.join()
        base.name=base.data.name=key
        rearrange_slots(base,[entry[0] for entry in stock[key]['materials']])
        combined.append(base)
    geo.OUT=OUT
    assets=geo.export(combined)
    for key,row in assets.items():
        row['sha256']=geo.digest(OUT/'fbx'/(Path(row['asset']).name+'.fbx'))
        row['sourceTriangles']=sum(stock[key]['lods'][0]['counts'])
        row['sourceSlots']=[s[0] for s in stock[key]['materials']]
        row['bindings']={kitchen.GLASS:'/Game/Wayfarer/Materials/M_Glass_TwoSided'} if kitchen.GLASS in row['slots'] else {}
    report.update(assets=assets,blendSha256=geo.digest(b),installed=False)
    (OUT/'geometry.json').write_text(json.dumps(report,indent=2),encoding='utf8')

if __name__=='__main__':main()
