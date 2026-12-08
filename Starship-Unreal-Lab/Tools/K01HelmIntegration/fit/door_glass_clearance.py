"""Check final cabin GLB geometry against native moving doors and laminated window triangles."""
import hashlib
import importlib
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stock_parts import EVIDENCE, SOURCE, emit
from visible_overlap import fbx2json

NATIVE = Path(sys.argv[sys.argv.index("--")+1]).resolve() if "--" in sys.argv else EVIDENCE.parent / "native-r2"
WINDSCREENS = ["part_01821", "part_01822", "part_01823"]
DOORS = {"negative": ["part_01075", "part_01078", "part_01079"],
         "positive": ["part_01081", "part_01084", "part_01085"]}
EPS = .0001


def native_triangles(rows):
    wanted = {r["id"]: r for r in rows}
    result = {}
    for batch in {r["fbx"] for r in rows}:
        importlib.reload(fbx2json)
        tree, _ = fbx2json.parse(str(SOURCE / "FBX" / batch), use_namedtuple=True)
        for g in next(n for n in tree.elems if n.id == b"Objects").elems:
            if g.id != b"Geometry":
                continue
            key = g.props[1].split(b"\0")[0].decode()
            if key not in wanted:
                continue
            data = {n.id: n.props[0] for n in g.elems if n.id in (b"Vertices", b"PolygonVertexIndex")}
            v = np.asarray(data[b"Vertices"]).reshape(-1, 3) * [100,-100,100] + wanted[key]["origin"]
            i = np.asarray(data[b"PolygonVertexIndex"])
            result[key] = v[np.where(i < 0, -1-i, i).reshape(-1, 3)]
    assert set(result) == set(wanted)
    return result


def candidate_triangles():
    path = NATIVE / "K01-helm.glb"
    with path.open("rb") as f:
        f.seek(12)
        length, _ = struct.unpack("<I4s", f.read(8))
        doc = json.loads(f.read(length))
        f.read(8)
        blob = np.memmap(path, dtype="u1", offset=f.tell(), mode="r")
    def accessor(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        dtype = {5126: "<f4", 5125: "<u4"}[a["componentType"]]
        width = {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.frombuffer(blob, dtype, a["count"]*width, view.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,width)
    modules = {r["asset"].split(".")[-1]: r["name"] for r in json.loads((NATIVE/"runtime.json").read_bytes())["modules"]}
    materials = {v["code"]: k for k,v in json.loads((NATIVE/"materials-source.json").read_bytes()).items()}
    indexed = {}
    for m in doc["meshes"]:
        for p in m["primitives"]:
            name = materials[doc["materials"][p["material"]]["name"]]
            pos = accessor(p["attributes"]["POSITION"])[:,[0,2,1]].astype(float)*100
            indexed[modules[m["name"]],name] = pos, accessor(p["indices"]).reshape(-1,3)
    for ob in json.loads((NATIVE/"source-map.json").read_bytes())["objects"]:
        arrays = []
        for key,start,count in ob["primitiveRanges"]:
            vertices, indices = indexed[ob["module"],key]
            arrays.append(vertices[indices[start:start+count]])
        yield ob, np.concatenate(arrays)


def bounds(tris):
    pts = tris.reshape(-1,3)
    return np.array([pts.min(0), pts.max(0)])


def box_distance(a,b):
    gap = np.maximum(np.maximum(a[0]-b[1],b[0]-a[1]),0)
    return float(np.linalg.norm(gap))


def unit(v):
    return v / np.linalg.norm(v)


def cut_by_plane(tri, d):
    pts = [p for p,k in zip(tri,d) if abs(k) <= EPS]
    for i,j in [(0,1),(1,2),(2,0)]:
        if (d[i] > EPS and d[j] < -EPS) or (d[i] < -EPS and d[j] > EPS):
            pts.append(tri[i]+(tri[j]-tri[i])*(d[i]/(d[i]-d[j])))
    return pts


def intersection(a,b):
    """Clip both triangles to their line of plane intersection, retaining coplanar overlap."""
    an, bn = np.cross(a[1]-a[0],a[2]-a[0]), np.cross(b[1]-b[0],b[2]-b[0])
    if min(np.linalg.norm(an), np.linalg.norm(bn)) < 1e-10:
        return []
    an,bn = unit(an),unit(bn)
    da,db = (a-b[0]) @ bn,(b-a[0]) @ an
    if da.min()>EPS or da.max() < -EPS or db.min()>EPS or db.max() < -EPS:
        return []
    axis = np.cross(an,bn)
    if np.linalg.norm(axis) < 1e-8:
        if max(np.abs(da)) > EPS: return []
        # Clip the planar polygon using each oriented edge of the target triangle.
        poly = list(a)
        for i,j in [(0,1),(1,2),(2,0)]:
            if not poly: return []
            side = unit(np.cross(bn,b[j]-b[i]))
            out = []
            for u,v in zip(poly,poly[1:]+poly[:1]):
                du,dv = np.dot(u-b[i],side),np.dot(v-b[i],side)
                if du >= -EPS: out.append(u)
                if (du>=-EPS) != (dv>=-EPS): out.append(u+(v-u)*(du/(du-dv)))
            poly=out
        return poly
    axis = unit(axis)
    pa,pb = cut_by_plane(a,da),cut_by_plane(b,db)
    if not pa or not pb: return []
    ta,tb = np.asarray(pa) @ axis, np.asarray(pb) @ axis
    left, right = max(ta.min(),tb.min()), min(ta.max(),tb.max())
    if left > right+EPS: return []
    return [pa[0]+axis*(t-ta[0]) for t in (left,right)]


def tree(tris):
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(), np.arange(len(tris)*3).reshape(-1,3).tolist(), all_triangles=True)


def main():
    ids = set(WINDSCREENS + DOORS["negative"] + DOORS["positive"])
    manifest = json.loads((SOURCE/"import-manifest.json").read_bytes())["parts"]
    # Existing fixed glazing retainers determine which intersections, if any, are behind the frame.
    frameids = ["part_01838","part_01839","part_02460","part_02462"]
    stock = native_triangles([r for r in manifest if r["id"] in ids.union(frameids)])
    static_glass_mesh = {k:tree(stock[k]) for k in WINDSCREENS}
    glass_boxes = {k:bounds(stock[k]) for k in WINDSCREENS}
    original_frame = tree(np.concatenate([stock[k] for k in frameids]))
    doorboxes, doors = {}, {}
    for side, names in DOORS.items():
        sign = -1 if side=="negative" else 1
        tris = np.concatenate([stock[name] for name in names])
        closed, opened = tris+[0,sign*45.,0], tris+[0,sign*140.,0]
        doorboxes[side] = bounds(np.concatenate((closed,opened)))
        doors[side] = {"stock": names, "triangles": len(tris),"travelCm":95,
                       "continuousSweptBoundsCm": doorboxes[side].round(5).tolist(),
                       "minimumBoundsSeparationCm": 1e4,"nearestObject":None, "unseparatedObjects":[]}
    hit_records = []
    glass_candidates = defaultdict(int)
    fingerprints = {}
    total = 0
    for ob,tris in candidate_triangles():
        total+=len(tris)
        candidate = bounds(tris)
        name=ob["object"]
        fingerprints[name]=hashlib.sha256(tris.astype("<f4").tobytes()).hexdigest()
        for side,bb in doorboxes.items():
            gap=box_distance(candidate,bb)
            if gap < doors[side]["minimumBoundsSeparationCm"]:
                doors[side].update(minimumBoundsSeparationCm=round(gap,7),nearestObject=name)
            if gap <= EPS: doors[side]["unseparatedObjects"].append(name)
        for key,bb in glass_boxes.items():
            gap = box_distance(candidate,bb)
            if gap > EPS: continue
            glass_candidates[key]+=1
            view = (tris.max(axis=1) >= bb[0]-EPS).all(axis=1)&(tris.min(axis=1) <= bb[1]+EPS).all(axis=1)
            local = tris[view]
            if not len(local):continue
            pairs = static_glass_mesh[key].overlap(tree(local))
            cuts = []
            exposed = 0
            for gi,bi in pairs:
                ps = intersection(local[bi],stock[key][gi])
                if not ps:continue
                pts = list(ps)+[np.mean(ps,axis=0)]
                for p in pts:
                    look = p-[725,0,187]
                    hit = original_frame.ray_cast(Vector((725,0,187)),Vector(unit(look)),max(0,float(np.linalg.norm(look)-.001)))
                    if hit[2] is None: exposed+=1
                cuts.extend(ps)
            if cuts:
                xyz=np.asarray(cuts)
                hit_records.append({"window":key,"source":name,"module":ob["module"],"hits":len(cuts),"unmaskedWitnesses":exposed,
                                    "boundsCm":bounds(xyz).round(4).tolist()})
    with (NATIVE/"K01-helm.glb").open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    result={"units":"UE ship-local cm","glbSha256":digest,"sourceTriangles":total,"doorMotion":"Full continuous sweep, union bounds of hardware at both endpoints encloses every intermediate pose because motion is pure linear Y translation.",
            "doors":doors,"windows":{k:{"triangles":len(stock[k]),"boundsCm":bb.round(5).tolist(),"broadPhaseObjects":glass_candidates[k]} for k,bb in glass_boxes.items()},
            "physicalWindowContacts":hit_records,"frameMaskMeshes":frameids,
            "method":"Triangle BVH broadphase, noncoplanar segment and coplanar polygon clipping at 0.0001 cm; centre/end contact visibility tested against the original frame, exterior and gasket from the seated eye. Door results are conservative lower bounds."}
    previous=EVIDENCE/"before-window-fit-position-fingerprints.json"
    changed=[]
    if previous.exists():
        original=json.loads(previous.read_bytes())
        changed=sorted(k for k in (original.keys()|fingerprints.keys()) if fingerprints.get(k)!=original.get(k))
        result["positionFingerprints"]={"unchanged":len(fingerprints)-len(changed),"changed":changed}
    emit("door-glass-clearance.json",result)
    print(json.dumps({"doors":doors,"glass":hit_records,"windows":result["windows"]},ensure_ascii=False)[:18000],flush=True)
    if hit_records or any(d["unseparatedObjects"] for d in doors.values()):
        raise AssertionError("Residual original glass contact or unresolved continuous door sweep. See door-glass-clearance.json.")
    expected={name+suffix for name in ("Side console | formed cabin return","Lower sill | folded shoe") for suffix in ("",".001")}
    if previous.exists() and set(changed)!=expected:
        raise AssertionError(f"Expected precisely four edited source objects; found {changed}")


if __name__=="__main__":
    main()
