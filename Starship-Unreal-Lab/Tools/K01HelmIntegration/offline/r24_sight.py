"""Reopen both R24 variants and check the cabin fittings against the four live apertures."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r24_cabin as room


def inspect(model, variant, fit):
    proof=room.read_json(room.OUT/f"assembly-{variant}.json")
    if proof["sha256"]!=model:
        raise ValueError("Manifest is not for the reopened model")
    room.preview.select_visor(variant=="B")
    graph=bpy.context.evaluated_depsgraph_get()
    all_vertices,all_faces=[],[]
    owners=[]
    for row in proof["changes"]:
        o=bpy.data.objects.get(row["object"])
        if row["action"]=="remove":
            if o and not o.hide_render:
                raise ValueError(("Old part would be drawn",o.name))
            continue
        if not o or o.hide_render or any(c.hide_render for c in o.users_collection):
            raise ValueError(("Missing chosen part",variant,row))
        ev=o.evaluated_get(graph)
        mesh=ev.to_mesh()
        try:
            offset=len(all_vertices)
            all_vertices.extend(ev.matrix_world@v.co for v in mesh.vertices)
            mesh.calc_loop_triangles()
            all_faces.extend(tuple(offset+j for j in f.vertices) for f in mesh.loop_triangles)
            owners.extend([o.name]*len(mesh.loop_triangles))
        finally:
            ev.to_mesh_clear()
    tree=BVHTree.FromPolygons(all_vertices,all_faces,all_triangles=True)
    def author(xyz):
        return Vector((xyz[0],-xyz[1],xyz[2]))
    cuts={}
    for key,pane in fit["windows"].items():
        sheet=BVHTree.FromPolygons([author(v) for v in pane["vertices"]],pane["triangles"],all_triangles=True)
        cuts[key]=sorted({owners[i] for i,j in tree.overlap(sheet)})
    rays={}
    for xyz in ((725,0,187),(735,0,193),(725,8,187),(725,-8,187)):
        eye=author(xyz)
        report={}
        for key,screen in fit["screens"].items():
            a,b,_,d=map(author,screen["lcdCornersUV00_10_11_01"])
            blocked={}
            # R22 active widget is slightly inset; testing the physical LCD
            # almost to its edge is stricter than a centre-only line of sight.
            for i in range(81):
                for j in range(41):
                    point=a+(b-a)*(.005+.99*i/80)+(d-a)*(.005+.99*j/40)
                    direction=point-eye
                    hit=tree.ray_cast(eye,direction.normalized(),direction.length)
                    if hit[2] is not None:
                        name=owners[hit[2]]
                        blocked[name]=blocked.get(name,0)+1
            report[key]=blocked
        rays[str(xyz)]=report
    passed=not any(cuts.values()) and not any(b for views in rays.values() for b in views.values())
    return dict(modelSHA256=model,variant=variant,changedTriangles=len(all_faces),glassIntersections=cuts,
                eyeToLCDObstructions=rays,samplesPerDisplayPerEye=3321,passed=passed)


if __name__=="__main__":
    if Path(bpy.data.filepath).resolve()!=room.CANDIDATE:
        raise ValueError("Open the R24 master")
    model=room.preview.digest(room.CANDIDATE)
    fit=room.read_json(room.R23.parent/"fit.json")
    results=[inspect(model,v,fit) for v in ("A","B")]
    room.preview.select_visor(False)
    room.save_json(room.OUT/"sight-check.json",results)
    if not all(r["passed"] for r in results):
        raise ValueError(results)
    print("Both cabin variants: all three glass panes and four eye positions clear")
