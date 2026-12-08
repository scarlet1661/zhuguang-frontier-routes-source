"""True transverse section in a render-only copy of the forward left bearing."""
from pathlib import Path
import math
import sys

import bpy
import bmesh
from mathutils import Vector

sc=bpy.context.scene;deps=bpy.context.evaluated_depsgraph_get()
cut=bpy.data.materials.new("Fresh section | machined alloy")
cut.use_nodes=True;nt=cut.node_tree;nt.nodes.clear()
bs=nt.nodes.new("ShaderNodeBsdfPrincipled");nt.links.new(bs.outputs[0],nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
bs.inputs["Base Color"].default_value=(.33,.35,.34,1);bs.inputs["Metallic"].default_value=.59
bs.inputs["Roughness"].default_value=.38
selected=("Seat rail | extruded floor track","Seat works | captive runner","Seat works | carriage bearing cheek",
          "Seat works | under-flange carriage hook","Seat works | roller axle","Seat works | retained axle end",
          "Seat works | carriage underpan beam")
for obj in list(sc.objects):
    if obj.type not in {"MESH","CURVE"} or obj.name.startswith("Curved studio cyclorama"):continue
    box=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    if not (obj.name.startswith(selected) and max(p.y for p in box)<0 and min(p.x for p in box)<738.1<max(p.x for p in box)):
        obj.hide_render=True
        continue
    evaluated=obj.evaluated_get(deps)
    mesh=bpy.data.meshes.new_from_object(evaluated)
    bm=bmesh.new();bm.from_mesh(mesh);bm.transform(obj.matrix_world)
    for x,n in [(738.1,(1,0,0)),(731.5,(-1,0,0))]:
        result=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=.00001,
                                     plane_co=(x,0,0),plane_no=n,clear_outer=True)
        edges=[e for e in result["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if edges:
            fill=bmesh.ops.holes_fill(bm,edges=edges)
            for f in fill["faces"]:
                f.material_index=len(mesh.materials);f.smooth=False
    mesh.materials.append(cut);bm.to_mesh(mesh);bm.free()
    new=bpy.data.objects.new("Section | "+obj.name,mesh);sc.collection.objects.link(new)
    obj.hide_render=True

target=Vector((736.6,-29,42.7))
cam=sc.camera;cam.location=(770.4,-45.5,49.1)
cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.angle=math.radians(37)
data=bpy.data.lights.new("Section bounce","AREA");data.energy=19000;data.shape="DISK";data.size=45
light=bpy.data.objects.new(data.name,data);sc.collection.objects.link(light);light.location=(774,-56,79)
light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
sc.render.resolution_x=1360;sc.render.resolution_y=856;sc.cycles.samples=48
sc.render.filepath=str(Path(sys.argv[sys.argv.index("--")+1]).resolve())
bpy.ops.render.render(write_still=True)
