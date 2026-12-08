"""Build, check and export the revised K-01 berth; source B and the desktop assets are read-only."""
from pathlib import Path
import hashlib
import importlib
import json
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import mattress_deck as md
from mattress_deck import BASE, OUT, LAB, MIRROR, CLOTH, CORD, DECK, bedding


def source(part):
    parser=importlib.reload(bedding.fbx2json)
    row=bedding.rows[part]
    tree,_=parser.parse(str(LAB/"SourceData/FBX"/row["fbx"]),use_namedtuple=True)
    group=next(e for e in tree.elems if e.id==b"Objects")
    geom=next(e for e in group.elems if e.id==b"Geometry" and e.props[1].split(b"\0")[0]==part.encode())
    data={e.id:e.props[0] for e in geom.elems if e.id in (b"Vertices",b"PolygonVertexIndex")}
    xyz=np.array(data[b"Vertices"]).reshape(-1,3)*100.*MIRROR+row["origin"]
    tris=np.array(data[b"PolygonVertexIndex"]).reshape(-1,3).copy()
    tris[tris<0]=-1-tris[tris<0]
    return xyz,tris,geom


def original_uvs(part,xyz,tris,geom):
    layers=[]
    for layer in geom.elems:
        if layer.id!=b"LayerElementUV":
            continue
        fields={e.id:e.props[0] for e in layer.elems if len(e.props)>0}
        lookup=np.asarray(fields[b"UV"]).reshape(-1,2)
        mapping=fields.get(b"MappingInformationType")
        index=fields.get(b"UVIndex")
        ref=fields.get(b"ReferenceInformationType")
        if mapping==b"ByPolygonVertex":
            indices=np.arange(tris.size) if ref==b"Direct" else np.asarray(index)
        elif mapping in (b"ByVertice",b"ByControlPoint"):
            indices=tris.ravel() if ref==b"Direct" else np.asarray(index)[tris.ravel()]
        else:
            raise ValueError((mapping,ref))
        layers.append(lookup[indices].reshape(-1,3,2))
    if not layers:
        return
    uv_sets=[list(part.uv),list(part.uv)]
    i=0
    for t,points_index in enumerate(tris):
        p=xyz[points_index]
        if max(p[:,2])>53.01:
            continue
        reverse=np.dot(np.cross(p[1]-p[0],p[2]-p[0]),p.mean(axis=0)-(215,-245,33))<0
        for channel,uv in enumerate(uv_sets):
            arr=layers[min(channel,len(layers)-1)][t]
            uv[i]=arr[::-1] if reverse else arr
        i+=1
    return uv_sets


def world_mesh(obj):
    obj.data.calc_loop_triangles()
    verts=np.array([v.co[:] for v in obj.data.vertices])*MIRROR
    faces=[list(t.vertices) for t in obj.data.loop_triangles]
    return verts,faces,BVHTree.FromPolygons(verts.tolist(),faces,all_triangles=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    path=BASE/"K01-Bunk-TurnedBack-B.blend"
    baseline=json.loads((BASE/"geometry.json").read_bytes())
    assert baseline["blendSha256"]==hashlib.sha256(path.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.preferences.filepaths.save_version=0
    ob=bpy.data.objects[CLOTH]
    _,_,old_tree=world_mesh(ob)
    source_welt,_,_=source(CORD)
    old_distances=[old_tree.find_nearest(p)[3] for p in source_welt]
    bpy.data.objects.remove(ob,do_unlink=True)
    xyz,tris,raw=source(DECK)
    deck,retained=md.cabinet(xyz,tris)
    uv=original_uvs(deck,xyz,tris,raw)
    parts=[deck,md.mattress(),md.piping()]
    obs={p.ident:p.object() for p in parts}
    if uv is not None:
        mesh=obs[DECK].data
        for layer,source_uv in zip(mesh.uv_layers,uv):
            for face,values in zip(mesh.polygons,source_uv[:retained]):
                for li,p in zip(face.loop_indices,reversed(values)):
                    layer.data[li].uv=tuple(p)
    acts={r["actor"]:r for r in json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]}
    assets,trees={},{}
    for obj in obs.values():
        part=obj.name
        row=bedding.rows[part]
        assert not acts[part]["collisionEnabled"] and not acts[part]["mechanism"]
        points,faces,tree=world_mesh(obj)
        local=points-row["origin"]
        trees[part]=tree
        assert min(f.area for f in obj.data.loop_triangles)>1e-8
        assets[part]=dict(asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+part,
                          pivot=row["origin"],sourceTriangles=row["triangles"],triangles=len(faces),
                          sourceSlots=row["slots"],slots=[m.name for m in obj.data.materials],uvChannels=2,
                          bounds=[local.min(0).tolist(),local.max(0).tolist()])
    xy,z,n=md.cloth_section(75.73,1.07,19.)
    centers=np.column_stack((xy+n*.035,z))
    distances=[trees[CLOTH].find_nearest(p)[3] for p in centers]
    new_surf=[trees[CLOTH].find_nearest(p)[3] for p in parts[2].vertices]
    samples=[]
    for x,y in ((112,-240),(137,-215),(215,-240),(244,-275),(311,-240)):
        top=trees[DECK].ray_cast((x,y,68),(0,0,-1),20)[0]
        bot=trees[CLOTH].ray_cast((x,y,55),(0,0,1),15)[0]
        assert top is not None and bot is not None,(x,y)
        inset=top.z-bot.z
        assert .08<inset<.14,(x,y,inset)
        samples.append({"xyCm":[x,y],"seatZ":round(top.z,3),"mattressBottomZ":round(bot.z,3)})
    assert max(distances)<.11 and max(new_surf)<.43,(max(distances),max(new_surf))
    preserve={}
    for part in (bedding.BLANKET,bedding.PILLOW,bedding.WELT):
        _,faces,t=world_mesh(bpy.data.objects[part])
        assert not t.overlap(trees[DECK])
        assert len(faces)==baseline["assets"][part]["triangles"]
        preserve[part]=len(faces)
    result=dict(sourceBlendSha256=baseline["blendSha256"],chosen="B",assets=assets,
                lowerCabinetSourceTrianglesThroughZ53=retained,unchangedBCloth=preserve,
                largestOldPipingSurfaceDistanceCm=round(max(old_distances),3),
                largestNewPipingSurfaceDistanceCm=round(max(new_surf),3),
                largestNewPipingCentreDistanceCm=round(max(distances),3),
                supportPoints=samples,clothIntersectionsWithTray=0,desktopInstalled=False)
    path=OUT/"K01-Bunk-Mattress-Deck-R1.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    result["blendSha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    md.write_json(OUT/"geometry.json",result)
    fbx=OUT/"fbx";fbx.mkdir(exist_ok=True)
    for ident,obj in obs.items():
        row=assets[ident]
        origin=np.asarray(row["pivot"])*MIRROR
        for v in obj.data.vertices:
            v.co=(np.asarray(v.co)-origin)/100.
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(fbx/(Path(row["asset"]).name+".fbx")),use_selection=True,
                                  object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                                  apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("K-01 mattress and deck",[(k,v["triangles"]) for k,v in assets.items()],result["largestOldPipingSurfaceDistanceCm"],result["largestNewPipingSurfaceDistanceCm"],flush=True)


if __name__=="__main__":
    main()
