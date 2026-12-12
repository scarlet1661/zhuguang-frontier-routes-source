"""Use the frozen cabin exporter's centimetres, normals and tiled UVs for add-only zones."""
import os
import json
import sys
import hashlib
from pathlib import Path
import bpy

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools/K01HelmIntegration/native"))
import export_cabin as cabin
import gltf_metrics

changes = json.loads(Path(sys.argv[-2]).read_bytes())
source = Path(bpy.data.filepath)
assert hashlib.file_digest(source.open("rb"), "sha256").hexdigest() == changes["modelSHA256"]
# A ship-fixed rack cannot carry a sliding leaf. A separate movable anchor is required.
rows = [r for r in changes["changes"] if r["action"] == "add" and not r.get("movesWith")]
excluded = [r for r in changes["changes"] if r.get("movesWith")]
follow={}
if os.getenv("K01_ROUND") in ("1030","1031","1032"):
    for r in excluded[:]:
        if r["movesWith"] in ("n01115","n01127"):
            rows.append(r)
            excluded.remove(r)
            follow[r["object"]]=r.get("outerShell",r["movesWith"])
if changes["ticket"]=="ZG-K01-HOLD-C01-FULL-DENSITY" and os.getenv("K01_ROUND") in ("1030","1031","1032"):
    from mathutils import Matrix,Vector
    def basis(m):
        f=Matrix.Diagonal((1,-1,1,1))
        b=Matrix([m[k] for k in ("axisX","axisY","axisZ")]).transposed().to_4x4()
        b.translation=Vector(m["origin"])
        return f@b@f
    kit={item["instanceOf"]:item for item in excluded}
    slots=json.loads((source.parent/"cargo-mounts.json").read_bytes())["mounts"]
    assert sum(m["drawn"] for m in slots)==len(excluded)==27
    changes["parts"]=len(rows)
    changes["triangleDelta"]=sum(r["triangles"] for r in rows)
    for j,m in enumerate(slots):
        ref=kit[m["part"]]
        obj=bpy.data.objects[ref["object"]]
        copy=obj.copy()
        copy.name="C01 mount %02d"%j
        bpy.context.scene.collection.objects.link(copy)
        copy.matrix_world=basis(m)@basis(ref["placement"]).inverted()@obj.matrix_world
        c=m["condition"]
        rule="pallet_present" if "pallet present" in c else ("fore" if "fore row" in c else "aft")+"_row_"+("low" if "exactly 2" in c else "high")
        rows.append(dict(object=copy.name,zone="bay%d_"%m["slot"]+rule))
        changes["parts"]+=1
        changes["triangleDelta"]+=ref["triangles"]
    excluded.clear()
    bpy.context.view_layer.update()
groups = {r["object"]:follow.get(r["object"],r["zone"]) for r in rows}
assert len(groups) + len(excluded) == changes["parts"]
import bmesh
# Check each closed component in object-local space. The glTF exporter itself
# handles negative transform determinants. Never save over the supplied blend.
checked=set()
oriented={}
uncertain=[]
for name in groups:
    obj=bpy.data.objects[name]
    if obj.data.name in checked:
        continue
    checked.add(obj.data.name)
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    # Author kits may split every polygon. Reconnect only an inspection copy,
    # transferring winding back by face ID, never welding UV or material seams.
    ids=bm.faces.layers.int.new("original_index")
    for i,f in enumerate(bm.faces): f[ids]=i
    if not any(e.is_manifold for e in bm.edges):
        # The kit writes a closed loft before beginning the next one. Split
        # on the first fully paired edge set so touching flanges stay separate.
        edges=set()
        groups_to_weld=[]
        verts=[]
        for f in bm.faces:
            verts.extend(f.verts)
            for e in f.edges:
                edge=tuple(sorted(tuple(v.co) for v in e.verts))
                edges.symmetric_difference_update([edge])
            if not edges:
                groups_to_weld.append(verts)
                verts=[]
        if verts:groups_to_weld.append(verts)
        for batch in groups_to_weld:
            bmesh.ops.remove_doubles(bm,verts=batch,dist=.00008)
        bm.normal_update()
    unseen=set(bm.faces)
    changed_faces=[]
    while unseen:
        start=unseen.pop()
        faces=[start]
        for f in faces:
            for e in f.edges:
                for neighbor in e.link_faces:
                    if neighbor in unseen:
                        unseen.remove(neighbor)
                        faces.append(neighbor)
        if not all(e.is_manifold for f in faces for e in f.edges):
            uncertain.append(name)
            continue
        bmesh.ops.recalc_face_normals(bm,faces=faces)
        origin=faces[0].verts[0].co
        def volume(face):
            a=face.verts[0].co-origin
            return sum(a.dot((b.co-origin).cross(c.co-origin)) for b,c in zip(face.verts[1:-1],face.verts[2:]))
        if sum(map(volume,faces)) < -1.e-8:
            bmesh.ops.reverse_faces(bm,faces=faces)
        for f in faces:
            f.normal_update()
            if f.normal.dot(obj.data.polygons[f[ids]].normal)<-.98:
                changed_faces.append(f[ids])
    if changed_faces:
        oriented[name]=len(changed_faces)
        for i in changed_faces:obj.data.polygons[i].flip()
        obj.data.update()
    bm.free()
print("corrected faces",sum(oriented.values()),"unresolved islands",len(uncertain))
bpy.context.view_layer.update()
os.environ["K01_DETAIL_EXPORT"] = "1"
bpy.context.scene["k01_source_root"] = str(lab/"Automation/Evidence/K01HelmClayOptions/k01-line-cockpit")
cabin.classification = lambda obj: groups.get(obj.name)
cabin.main()
index = json.loads((cabin.OUT/"source-map.json").read_bytes())
assert set(groups) == {row["object"] for row in index["objects"]}
assert index["triangles"] == changes["triangleDelta"] - sum(r["triangles"] for r in excluded)
(cabin.OUT/"selection.json").write_text(json.dumps(dict(model=changes["modelSHA256"],selected=len(rows),
    triangles=index["triangles"],excludedForMotion=[r["object"] for r in excluded],oriented=oriented,openSections=uncertain),indent=2))
gltf_metrics.measure(cabin.OUT)
