"""Check native glass and equipment, sight opening and actual sidewall contacts."""
from pathlib import Path
import json
import math
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
EV=LAB/"Automation/Evidence/K01HelmIntegration"
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/"fit"))
from r13_console_wall import build,GROUP
from door_glass_clearance import native_triangles,WINDSCREENS
from visible_overlap import stock_trees,first


def object_tree(o,dg):
    ev=o.evaluated_get(dg)
    mesh=ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vs=list(ev.matrix_world @ v.co for v in mesh.vertices)
        fs=[tuple(f.vertices) for f in mesh.loop_triangles]
        return BVHTree.FromPolygons(vs,fs,all_triangles=True), +               np.asarray(vs)[np.asarray(fs)] if fs else np.empty((0,3,3))
    finally:
        ev.to_mesh_clear()


def verify(output=None):
    group=bpy.data.collections.get(GROUP) or build()
    bpy.context.view_layer.update()
    g=bpy.context.evaluated_depsgraph_get()
    trees={}
    verts={}
    degenerate={}
    for o in group.objects:
        tree,ts=object_tree(o,g)
        trees[o.name]=tree;verts[o.name]=ts
        bm=bmesh.new();bm.from_mesh(o.data)
        errors=[sum(not e.is_manifold for e in bm.edges),sum(f.calc_area()<1e-7 for f in bm.faces)]
        bm.free()
        if any(errors):
            degenerate[o.name]=errors
    assert not degenerate,degenerate
    rows=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
    ids={"part_00127","part_00128","part_02243","part_02287","part_01838","part_01839",*WINDSCREENS}
    native=native_triangles([r for r in rows if r["id"] in ids])
    pairs={}
    def check(name,tree,ts):
        bb=ts.reshape(-1,3)
        for part,t in trees.items():
            ps=verts[part].reshape(-1,3)
            if np.any(bb.max(0)<ps.min(0)) or np.any(bb.min(0)>ps.max(0)):
                continue
            crossings=t.overlap(tree)
            if crossings:
                idx=np.unique([i for i,j in crossings])
                pts=verts[part][idx].reshape(-1,3)
                pairs.setdefault(name,[]).append([part,len(crossings),np.round([pts.min(0),pts.max(0)],1).tolist()])
    for name,ts in native.items():
        ts=ts*[1,-1,1]
        tree=BVHTree.FromPolygons(ts.reshape(-1,3),np.arange(ts.size//3).reshape(-1,3).tolist(),all_triangles=True)
        check(name,tree,ts)
    names=json.loads((EV/"native-r12/source-map.json").read_bytes())["objects"]
    for row in names:
        a,b=np.asarray(row["nativeBounds"])
        if a[0]>889 or b[0]<664 or b[2]<32 or a[2]>143 or max(abs(a[1]),abs(b[1]))<157:
            continue
        ob=bpy.data.objects.get(row["object"])
        if not ob or ob.type not in {"MESH","CURVE","FONT","SURFACE"}:
            continue
        tree,ts=object_tree(ob,g)
        if ts.size:
            check(row["object"],tree,ts)
    rays=json.loads((EV/"craft-r13/r12/front-sections.json").read_bytes())
    contacts={}
    for name,records in rays.items():
        sign=-1 if name.startswith("starboard") else 1
        eye=Vector((556.21,sign*138.65,167.70))
        result=[]
        for row in records:
            p=Vector(row["hit"]["pointCm"]);p.y*=-1
            axis=(p-eye).normalized()
            hits=[]
            for obj,t in trees.items():
                pt,normal,i,dist=t.ray_cast(eye,axis)
                if i is not None and normal.dot(axis)<0:
                    hits.append((dist,obj))
            if not hits:
                raise ValueError(("Witness still reaches the original hold",name,row))
            d,ob=min(hits)
            assert d+3<row["hit"]["depthCm"],(row,ob,d)
            result.append([row["pixel"],row["hit"]["part"],ob,round(d,2)])
        contacts[name]=result
    expected_retired=set(json.loads((EV/"native-r12/shipping-flightdeck.json").read_bytes())["retire"])
    stock_rows=[r for r in rows if r["id"] not in expected_retired and r["id"] not in WINDSCREENS
                and r["boundsMax"][0]>680 and r["boundsMin"][0]<940 and r["boundsMin"][2]<255
                and r["boundsMax"][2]>65 and r["boundsMax"][1]>-310 and r["boundsMin"][1]<310]
    stock=stock_trees(stock_rows)[1]
    keep={row["object"] for row in names}
    vis={o.name:o.hide_get() for o in bpy.context.scene.objects}
    for o in bpy.context.scene.objects:
        if (o.name not in keep or o.hide_render or not o.visible_camera or
            o.name.startswith(("Transparency |","Side transparency |"))):
            o.hide_set(True)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    eye=Vector((725,0,187))
    sight={}
    for id in WINDSCREENS:
        seen=old_seen=total=0
        for a,b,c in native[id]*[1,-1,1]:
            for j in range(18):
                for k in range(18-j):
                    f=(j+1/3)/18;h=(k+1/3)/18
                    p=Vector(a+(b-a)*f+(c-a)*h)
                    axis=(p-eye).normalized()
                    length=(p-eye).length
                    total+=1
                    _,od=first(stock,eye,axis)
                    ok,pt,_,_,ob,_=bpy.context.scene.ray_cast(deps,eye,axis,distance=length-.11)
                    if od<length-.11 or ok:continue
                    old_seen+=1
                    blocked=any(t.ray_cast(eye,axis,length-.11)[2] is not None for t in trees.values())
                    seen+=not blocked
        sight[id]={"targetSamples":total,"clearR12":old_seen,"clearR13":seen}
    for name,old_visible in vis.items(): bpy.data.objects[name].hide_set(old_visible)
    bpy.context.view_layer.update()
    result={"collection":GROUP,"triangles":sum(len(ts) for ts in verts.values()),"objects":len(trees),
            "witnesses":contacts,"nativeGlassAtOriginalSeatedEye":sight,"intersectedObjects":pairs,"defectiveMeshes":degenerate}
    out=output or EV/"craft-r13/console-geometry.json"
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(json.dumps(result,indent=1),encoding="utf8")
    print("CONTACTS",sorted(pairs))
    print("RAYS",contacts)
    print("PILOT",sight)
    assert not any(n in pairs for n in WINDSCREENS),[pairs[n] for n in WINDSCREENS if n in pairs]
    assert not any(n in pairs for n in ("Reference rack, pedal shaft and side stations","Screen flight",
                                        "Screen nav","Screen berth","Screen systems","part_02287"))


def render_clay(output=None, phases=("before","after")):
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=5
    scene.cycles.max_bounces=1
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=960,540,100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="Standard"
    scene.view_settings.exposure=0
    # Include the two retained production jambs even where the editable
    # studio scene relied on the separate base ship for these static actors.
    rows=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
    for name,ts in native_triangles([r for r in rows if r["id"] in {"part_00127","part_00128"}]).items():
        if bpy.data.objects.get(name) and not bpy.data.objects[name].hide_render:
            continue
        p=(ts*[1,-1,1]).reshape(-1,3)
        m=bpy.data.meshes.new("Inspection | "+name)
        m.from_pydata(p.tolist(),[],np.arange(len(p)).reshape(-1,3).tolist())
        m.update()
        o=bpy.data.objects.new("Inspection | "+name,m)
        scene.collection.objects.link(o)
    mat=bpy.data.materials.new("Inspection material | R13 plaster")
    mat.use_nodes=True
    n=mat.node_tree.nodes
    links=mat.node_tree.links
    n.clear()
    geom=n.new("ShaderNodeNewGeometry")
    light=n.new("ShaderNodeVectorMath");light.operation="DOT_PRODUCT"
    links.new(geom.outputs["Normal"],light.inputs[0]);light.inputs[1].default_value=(-.56,.34,.73)
    energy=n.new("ShaderNodeMath");energy.operation="MULTIPLY_ADD"
    links.new(light.outputs["Value"],energy.inputs[0]);energy.inputs[1].default_value=.27;energy.inputs[2].default_value=.41
    ao=n.new("ShaderNodeAmbientOcclusion");ao.samples=6;ao.inputs["Distance"].default_value=5.4
    shade=n.new("ShaderNodeMath");shade.operation="MULTIPLY"
    links.new(energy.outputs[0],shade.inputs[0]);links.new(ao.outputs["AO"],shade.inputs[1])
    emit=n.new("ShaderNodeEmission");links.new(shade.outputs[0],emit.inputs[0])
    end=n.new("ShaderNodeOutputMaterial");links.new(emit.outputs[0],end.inputs["Surface"])
    bpy.context.view_layer.material_override=mat
    cam=bpy.data.objects.new("Inspection | true player-side optics",bpy.data.cameras.new("Inspection R13"))
    scene.collection.objects.link(cam);scene.camera=cam
    cam.data.sensor_fit="HORIZONTAL";cam.data.clip_start=.05;cam.data.clip_end=2000.
    cam.data.angle=math.radians(57)
    out=output or EV/"craft-r13/inspection/console"
    out.mkdir(parents=True,exist_ok=True)
    for tag,sign in (("starboard",-1),("port",1)):
        cam.location=(556.21,sign*138.65,167.70)
        target=Vector((646.19,sign*167.98,135.4))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        for phase in phases:
            bpy.data.collections[GROUP].hide_render=phase=="before"
            scene.render.filepath=str(out/f"{tag}-{phase}-clay.png")
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    verify()
    if "--render" in sys.argv:
        render_clay()
