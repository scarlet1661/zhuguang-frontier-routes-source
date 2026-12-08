"""Verify the eleven orphan fastener islands against the assembled R18 ship and remove them."""
from collections import defaultdict
from pathlib import Path
import hashlib
import json

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
EV=LAB/"Automation/Evidence/K01HelmIntegration"
EVIDENCE=LAB.parent/"交付包/Antigravity-逐光美术/工程-红隼现装小件落座复核/evidence/r17_triage_27items.json"
RACK="Reference rack, pedal shaft and side stations"
GROUPS={"GRP-A","GRP-B1","GRP-B2","GRP-C","GRP-D"}


def polygon_snapshot(mesh, exclude):
    h=hashlib.sha256()
    for face in mesh.polygons:
        if any(i in exclude for i in face.vertices):
            continue
        values=tuple((tuple(mesh.vertices[mesh.loops[i].vertex_index].co),
                      tuple(round(n,6) for n in mesh.corner_normals[i].vector),
                      tuple(tuple(round(a,6) for a in l.data[i].uv) for l in mesh.uv_layers))
                     for i in face.loop_indices)
        h.update(repr((face.material_index,values)).encode())
    return h.hexdigest()


def apply():
    rows=json.loads(EVIDENCE.read_bytes())["items27"]
    pins=[r for r in rows if r["group"].split("_")[0] in GROUPS]
    assert len(pins)==11
    obj=bpy.data.objects[RACK]
    mesh=obj.data
    pts=[obj.matrix_world@v.co for v in mesh.vertices]
    # Imported hard normals split one hex head into 55 corners at 19 geometric positions.
    keys=[tuple(round(t,4) for t in p) for p in pts]
    links=defaultdict(set)
    ids=defaultdict(set)
    for i,k in enumerate(keys):
        ids[k].add(i)
    for e in mesh.edges:
        a,b=(keys[v] for v in e.vertices)
        links[a].add(b)
        links[b].add(a)
    delete=set()
    report=[]
    for row in pins:
        x,y,z=row["r17CentroidUE"]
        expected=Vector((x,-y,z))
        start=min(range(len(pts)),key=lambda i:(pts[i]-expected).length_squared)
        seen={keys[start]}
        pending=list(seen)
        while pending:
            k=pending.pop()
            new=links[k]-seen
            seen.update(new)
            pending.extend(new)
        cluster=set.union(*(ids[k] for k in seen))
        centre=sum((Vector(k) for k in seen),Vector())/len(seen)
        error=(centre-expected).length
        if len(seen)!=19 or len(cluster)!=55 or error>.18 or cluster&delete:
            raise ValueError((row["idx"],len(seen),len(cluster),round(error,4)))
        if row["support"]["totalOverlapTriPairs"]!=0 or row["support"]["minDistRetainedHullCm"]<=.1:
            raise ValueError(("Unexpected retained support",row["idx"]))
        delete.update(cluster)
        report.append(dict(id=row["idx"],centre=list(centre),sourceCentreDeltaCm=error,
                           previousNearestStockHullCm=row["support"]["minDistRetainedHullCm"],
                           evidence=row["group"],vertices=sorted(cluster)))
    shell_faces=[tuple(f.vertices) for f in mesh.polygons if not delete.intersection(f.vertices)]
    stock_tree=BVHTree.FromPolygons(pts,shell_faces)
    previous=json.loads((EV/"native-r18/source-map.json").read_bytes())["objects"]
    dep=bpy.context.evaluated_depsgraph_get()
    cache={RACK:stock_tree}
    for r in report:
        spatial=[pts[i] for i in r["vertices"]]
        centre=r["centre"]
        possible=[row for row in previous if all(row["nativeBounds"][0][i]-6<centre[i]<
                  row["nativeBounds"][1][i]+6 for i in range(3))]
        measured=[]
        members=set(r["vertices"])
        fids=[tuple(f.vertices) for f in mesh.polygons if set(f.vertices)<=members]
        pin=BVHTree.FromPolygons(pts,fids)
        for row in possible:
            name=row["object"]
            if name not in cache:
                e=bpy.data.objects[name].evaluated_get(dep)
                m=e.to_mesh()
                try:
                    cache[name]=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],
                                                    [tuple(p.vertices) for p in m.polygons])
                finally:
                    e.to_mesh_clear()
            tree=cache[name]
            if tree.overlap(pin):
                raise ValueError(("This fastener now has an attachment",r["id"],name))
            distances=[tree.find_nearest(q)[3] for q in spatial]
            measured.append((min(x for x in distances if x is not None),name))
        dist,r["closestInstalledSurface"]=min(measured)
        r["R18gapCm"]=round(dist,4)
        if dist<.12:
            raise ValueError(("Possible working contact",r["id"],dist))
        del r["vertices"]
    fingerprint=polygon_snapshot(mesh,delete)
    face_count=len(mesh.polygons)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i] for i in sorted(delete)],context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if polygon_snapshot(mesh,set())!=fingerprint:
        raise ValueError("An unrelated corner, finish or UV changed")
    out=EV/"craft-r19/inspection"
    out.mkdir(parents=True,exist_ok=True)
    proof=dict(islands=report,removedVertices=len(delete),removedPolygons=face_count-len(mesh.polygons),
               exactSurvivingFaceCount=len(mesh.polygons),survivingCornerFingerprint=fingerprint)
    (out/"orphan-fasteners.json").write_text(json.dumps(proof,indent=2),encoding="utf8")
    print("Confirmed detached fasteners",[(r["id"],r["R18gapCm"]) for r in report])
    return [RACK]
