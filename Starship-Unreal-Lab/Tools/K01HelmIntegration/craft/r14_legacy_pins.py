"""Identify the obsolete bolt heads left suspended next to the two LCDs in the reference aggregate."""
from pathlib import Path
import json
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
EV=HERE.parents[2]/"Automation/Evidence/K01HelmIntegration"
RACK="Reference rack, pedal shaft and side stations"


def apply():
    obj=bpy.data.objects[RACK];mesh=obj.data
    stations=[(857.91,135.68,7091,7428),(877.58,134.79,7036,7373),(871.36,119.90,7146,7483)]
    comps=[]
    for x,z,l,r in stations:
        for side,start in ((1,l),(-1,r)):
            ids=set(range(start,start+55))
            pt=[obj.matrix_world@mesh.vertices[i].co for i in ids]
            center=sum(pt,Vector())/len(pt)
            if (center-Vector((x,side*117.96,z))).length>.03:
                raise ValueError("The legacy rack mesh differs from the measured source")
            comps.append((center,ids,pt))
    all_pins=set.union(*(v for _,v,_ in comps))
    verts=[obj.matrix_world@v.co for v in mesh.vertices]
    kept=[p for p in mesh.polygons if not all_pins.intersection(p.vertices)]
    tree=BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in kept])
    records=json.loads((EV/"native-r13/source-map.json").read_bytes())["objects"]
    g=bpy.context.evaluated_depsgraph_get()
    trees={RACK:tree}; measures=[]; delete=set()
    def get_tree(name):
        if name not in trees:
            eu=bpy.data.objects[name].evaluated_get(g)
            m=eu.to_mesh()
            try:
                trees[name]=BVHTree.FromPolygons([eu.matrix_world@v.co for v in m.vertices],
                    [tuple(p.vertices) for p in m.polygons])
            finally:eu.to_mesh_clear()
        return trees[name]

    for c,indices,pts in comps:
        nearest=[]
        for row in records:
            a,b=row["nativeBounds"];name=row["object"]
            if any(a[k]>c[k]+12 or b[k]<c[k]-12 for k in range(3)):continue
            tr=get_tree(name)
            ds=[tr.find_nearest(v)[3] for v in pts]
            dist=min((d for d in ds if d is not None),default=999.)
            nearest.append((dist,name))
        d,name=min(nearest)
        old_dist=min(x[0] for x in nearest if x[1]==RACK)
        bolt_faces=[tuple(p.vertices) for p in mesh.polygons if set(p.vertices)<=indices]
        bolt_tree=BVHTree.FromPolygons(verts,bolt_faces)
        touches=[part for _,part in nearest if get_tree(part).overlap(bolt_tree)]
        # All three original hex heads share one old Y mounting plane on each side.
        # There is no backing plate in the installed assembly. Remove a head only
        # when it is detached from the original structure and every new part.
        remove=old_dist>.20 and d>.10 and not touches
        measures.append(dict(center=list(c),closestVisibleSourceCm=d,gapToOriginalRackCm=old_dist,
                             nearest=name,triangleIntersections=touches,removed=remove))
        if remove:delete.update(indices)
    if len(delete)<110:raise ValueError(measures)
    def preserved(m,exclude):
        answer=[]
        for p in m.polygons:
            if exclude.intersection(p.vertices):continue
            data=tuple((tuple(m.vertices[m.loops[k].vertex_index].co),
                        tuple(round(a,5) for a in m.corner_normals[k].vector),
                        tuple(tuple(round(z,6) for z in layer.data[k].uv) for layer in m.uv_layers)) for k in p.loop_indices)
            answer.append((p.material_index,data))
        return answer
    original=preserved(mesh,delete)
    if any(set(p.vertices).intersection(delete) and not set(p.vertices)<=delete for p in mesh.polygons):
        raise ValueError("A bolt still shares support faces")
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i] for i in sorted(delete)],context="VERTS")
    bm.to_mesh(mesh);bm.free();mesh.update()
    result=preserved(mesh,set())
    if original!=result:
        raise ValueError("An unrelated face, material, UV or corner normal changed during removal")
    return [RACK],{"removedLoosePins":sum(r["removed"] for r in measures),
                   "unrelatedPolygonsPreserved":len(original),"allSixOldFasteners":measures}

