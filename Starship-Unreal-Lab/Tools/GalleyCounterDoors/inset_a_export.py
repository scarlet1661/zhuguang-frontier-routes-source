"""Export the closed inset assembly at the existing K-01 actor pivots for the isolated client."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import sys

import bpy
import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from GalleyCounterDoors.doors_c import LAB, export_meshes
from GalleyCounterDoors.inset_a import MODEL, OUT, ROOT
from forms import MIRROR, material


def islands(mesh):
    neighbours=[[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices
        neighbours[a].append(b)
        neighbours[b].append(a)
    pending=set(range(len(neighbours)))
    found=[]
    while pending:
        todo=[pending.pop()]
        group=set(todo)
        while todo:
            for i in neighbours[todo.pop()]:
                if i in pending:
                    pending.remove(i)
                    group.add(i)
                    todo.append(i)
        xyz=np.array([mesh.vertices[i].co[:] for i in group])
        size=xyz.max(0)-xyz.min(0)
        centre=(xyz.min(0)+xyz.max(0))*.5
        found.append((group,centre,size))
    return found


def faces(obj):
    # Compare oriented polygon corners and both UVs, including the material at each face.
    mesh=obj.data
    layers=list(mesh.uv_layers)
    result=Counter()
    for face in mesh.polygons:
        corners=[]
        for i in face.loop_indices:
            point=mesh.vertices[mesh.loops[i].vertex_index].co
            corners.append(tuple(point)+tuple(v for uv in layers for v in uv.data[i].uv))
        start=min(range(len(corners)),key=corners.__getitem__)
        result[(obj.material_slots[face.material_index].material.name,face.use_smooth,
                tuple(corners[start:]+corners[:start]))]+=1
    return result


def keep(mesh,vertices):
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.index_update()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in vertices],context='VERTS')
    bm.to_mesh(mesh)
    mesh.update()
    bm.free()


def partition(parent,assignments):
    src=bpy.data.objects[parent]
    original=faces(src)
    groups=islands(src.data)
    left=set(range(len(src.data.vertices)))
    parts=[]
    for key,test in assignments:
        candidates=[group for group,centre,size in groups if test(centre,size)]
        assert len(candidates)==1,(parent,key,[(np.round(c,2).tolist(),np.round(s,2).tolist()) for _,c,s in groups])
        group=candidates[0]
        assert group<=left
        ob=src.copy()
        ob.data=src.data.copy()
        ob.name=ob.data.name=key
        bpy.context.collection.objects.link(ob)
        keep(ob.data,group)
        left-=group
        parts.append(ob)
    keep(src.data,left)
    actual=faces(src)
    for ob in parts:
        actual.update(faces(ob))
    assert actual==original,(parent,'surface or UV mismatch')


def main():
    bpy.ops.wm.open_mainfile(filepath=str(MODEL))
    manifest={r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
    flags={r['actor']:r for r in json.loads((LAB/'SourceData/runtime-bindings.json').read_bytes())['actors']}
    component_ids=[162,168,169,170,171,202,203,1334,1335,1418,1419,1420,1421]
    retired=[f'part_{i:05d}' for i in (*range(1336,1340),*range(1385,1389),*range(1393,1397))]
    for key in retired:
        assert key not in bpy.context.scene.objects and not flags[key]['mechanism'] and not flags[key]['collisionEnabled'],key
    # K-01's existing level owns these static actors. Distribute real concealed
    # hardware to them so that we can test the exact surface without recooking
    # the entire level or loading the old blades over the new door.
    ownership={}
    tabs=[('part_01336',lambda c,s:s[2]<1.1 and abs(c[0]+66.625)<.08 and c[2]<40),
          ('part_01337',lambda c,s:s[2]<1.1 and abs(c[0]+66.625)<.08 and c[2]>65),
          ('part_01338',lambda c,s:4.1<s[2]<5.1 and c[0]<0),
          ('part_01339',lambda c,s:4.1<s[2]<5.1 and c[0]>0)]
    partition('part_00168',tabs)
    for key,_ in tabs: ownership[key]='part_00168'
    for i in range(4):
        hinge=f'part_{1418+i:05d}'
        pieces=[(f'part_{1385+i:05d}',lambda c,s:.37<s[0]<.41 and 4.9<s[2]<5.2),
                (f'part_{1393+i:05d}',lambda c,s:.75<s[0]<.8 and 2.18<s[2]<2.38)]
        partition(hinge,pieces)
        for key,_ in pieces: ownership[key]=hinge
    assert set(ownership)==set(retired)
    for key,parent in ownership.items():
        assert flags[key]['node']==flags[parent]['node']
        component_ids.append(int(key[5:]))
    old_slots={}
    old_counts={}
    old_pivots={}
    for previous in (ROOT.parent/'fixed-a',ROOT/'closed-detail',ROOT/'front-c-louvers',ROOT/'front-c-louvers/right-edge-pulls'):
        for key,info in json.loads((previous/'native-stock.json').read_bytes()).items():
            old_slots[key]=[v[0] for v in info['materials']]
            old_counts[key]=sum(info['lods'][0]['counts'])
        for key,info in json.loads((previous/'geometry.json').read_bytes())['assets'].items():
            old_pivots[key]=info['pivot']
    objects,assets={},{}
    for number in component_ids:
        key=f'part_{number:05d}'
        obj=bpy.data.objects[key]
        row=manifest[key]
        pivot=old_pivots.get(key,row['origin'])
        assert not flags[key]['mechanism'] and not flags[key]['collisionEnabled']
        if number in (202,203):
            # The two internal door stops retain the ship's rubber on their contact face.
            obj.data.materials.append(material('mat_0000'))
            highest=min(poly.center.y for poly in obj.data.polygons)
            for poly in obj.data.polygons:
                if poly.center.y < highest+.02:
                    poly.material_index=len(obj.data.materials)-1
        # The cabinet boolean leaves behind an unused die-material slot.
        used={p.material_index for p in obj.data.polygons}
        for idx in reversed(range(len(obj.data.materials))):
            if idx not in used:
                obj.data.materials.pop(index=idx)
        slots=[s.material.name.split('.')[0] for s in obj.material_slots]
        assert len(slots)==len(set(slots)),(key,slots)
        for slot,name in zip(obj.material_slots,slots):
            slot.material=material(name)
        obj.data.calc_loop_triangles()
        triangles=list(obj.data.loop_triangles)
        assert len(obj.data.uv_layers)==2 and triangles,(key,'UVs or triangles')
        assert min(t.area for t in triangles)>1e-9,(key,'degenerate')
        assert set(t.material_index for t in triangles)==set(range(len(slots))),(key,slots)
        source=old_slots.get(key,row['slots'])
        assert set(source)<=set(slots),(key,'source slots',source,slots)
        bounds=np.array([v.co[:] for v in obj.data.vertices])*MIRROR-np.array(pivot)
        objects[key]=obj
        assets[key]=dict(asset='/Game/Wayfarer/Meshes/'+Path(row['fbx']).stem+'_'+key,
                         pivot=pivot,slots=slots,sourceSlots=source,sourceTriangles=old_counts.get(key,row['triangles']),
                         triangles=len(triangles),uvChannels=2,
                         bounds=[bounds.min(axis=0).tolist(),bounds.max(axis=0).tolist()])
    folder=OUT/'fbx';folder.mkdir(exist_ok=True)
    export_meshes(folder,objects,assets)
    receipt=dict(assets=assets,retiredOldForms=retired,insideHardwareByStaticActor=ownership,
                 blendSha256=hashlib.sha256(MODEL.read_bytes()).hexdigest())
    (OUT/'geometry.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    print('Inset A Shipping exports',len(assets),[r['triangles'] for r in assets.values()],flush=True)


if __name__=='__main__':
    main()
