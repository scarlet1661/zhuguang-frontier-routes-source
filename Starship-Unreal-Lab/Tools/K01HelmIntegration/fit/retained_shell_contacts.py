"""Physical retained K-01 cabin solid intersections, with first-surface exposure of each seam."""
from collections import Counter
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from door_glass_clearance import EVIDENCE, SOURCE, NATIVE, EPS, emit, tree, bounds, box_distance, intersection, candidate_triangles, native_triangles

LOOK = ["pilot-workspace","over-shoulder","bridge-three-quarter","heels","knee-service","demist-service","forward","walk-in"]
FOV_RATIO = 16/9


def cameras():
    base=EVIDENCE.parents[1]/"K01HelmClayOptions/k01-line-cockpit/day/cameras.json"
    cams=json.loads(base.read_bytes())
    out={}
    for k in LOOK:
        if k in cams:
            cm=cams[k]
            mat=np.asarray(cm["matrix"])
            # Camera was authored in Blender; convert camera basis to UE ship cm.
            m=np.diag([1,-1,1])@mat[:3,:3]
            out[k]=(np.asarray(cm["eye"])*[1,-1,1],m[:,0],m[:,1],-m[:,2],np.tan(np.radians(cm["horizontalFov"])/2))
    out["forward"]=(np.array([725.,0.,187.]),np.array([0.,1.,0.]),np.array([0.,0.,1.]),np.array([1.,0.,0.]),np.tan(np.radians(76/2)))
    f=np.array([248.,0.,-50.]);f/=np.linalg.norm(f)
    right=np.array([0.,1.,0.])
    out["walk-in"]=(np.array([590.,0.,168.]),right,np.cross(f,right),f,np.tan(np.radians(76/2)))
    return out


def main():
    manifest=json.loads((SOURCE/"import-manifest.json").read_bytes())
    actors={a["actor"]:a for a in json.loads((SOURCE/"runtime-bindings.json").read_bytes())["actors"]}
    retired=set(json.loads((EVIDENCE/"retired.json").read_bytes()))
    rows=[r for r in manifest["parts"] if r["id"] not in retired and
          actors[r["id"]]["kind"]=="visual" and not actors[r["id"]]["mechanism"] and
          r["id"] not in ("part_01821","part_01822","part_01823") and
          "FlightPressureDoor" not in r["sourcePath"] and
          not box_distance(np.array([r["boundsMin"],r["boundsMax"]]),np.array([[417.,-305.,-15.],[1080.,305.,300.]]))]
    original=native_triangles(rows)
    live=json.loads((EVIDENCE.parents[1]/"Cabin608/native/reopen.json").read_bytes())
    row_by_id={r["id"]:r for r in rows}
    for name,record in live.items():
        if name in original:
            lod=record["lods"][0]
            original[name]=np.asarray(lod["positions"])[np.asarray(lod["indices"]).reshape(-1,3)]+row_by_id[name]["origin"]
    cameras_=cameras()
    orig_box={k:bounds(ts) for k,ts in original.items()}
    orig_bvh={k:tree(ts) for k,ts in original.items()}
    scene=bpy.context.scene
    wanted={o["object"] for o in json.loads((NATIVE/"source-map.json").read_bytes())["objects"]}
    for ob in scene.objects:
        if ob.type in ("MESH","CURVE","FONT","SURFACE") and ob.name not in wanted: ob.hide_set(True)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    allstock=tree(np.concatenate(list(original.values())))
    records=[]; counts=Counter()
    per_frame=Counter()
    for ob,tris in candidate_triangles():
        candidate=bounds(tris)
        possible=[k for k,b in orig_box.items() if box_distance(candidate,b)<=EPS]
        counts["objects"]+=1; counts["candidateTriangles"]+=len(tris)
        counts["aabbPairs"]+=len(possible)
        if not possible:continue
        mesh=tree(tris)
        for k in possible:
            pairs=mesh.overlap(orig_bvh[k])
            if not pairs:continue
            # Triangles are fully tested even when their visible section is too small to classify by screenshot.
            counts["trianglePairs"]+=len(pairs)
            cuts=[]
            for i,j in pairs:
                segment=intersection(tris[i],original[k][j])
                if segment:cuts.append(np.mean(segment,axis=0))
            if not cuts:continue
            points=np.asarray(cuts)
            tested=points
            seen={}
            for cam,(eye,right,up,forward,tan) in cameras_.items():
                visible=[]
                world=[]
                for pt in tested:
                    d=pt-eye
                    depth=d@forward
                    if depth<=1:continue
                    x=(d@right)/(depth*tan);y=(d@up)/(depth*tan/FOV_RATIO)
                    if abs(x)>1 or abs(y)>1:continue
                    ray=d/np.linalg.norm(d)
                    dist=float(np.linalg.norm(d))-.025
                    if allstock.ray_cast(Vector(eye),Vector(ray),dist)[2] is not None:continue
                    hit=scene.ray_cast(deps,Vector(eye*np.array([1,-1,1])),Vector(ray*np.array([1,-1,1])),distance=dist)[0]
                    if hit:continue
                    visible.append([round((1+x)*640),round((1-y)*360)])
                    world.append(pt.round(3).tolist())
                if visible:
                    seen[cam]={"samples":len(visible),"pixelExamples":visible[:6],"shipCmExamples":world[:6],
                               "shipCmBounds":bounds(np.asarray(world)).round(3).tolist(),
                               "pixelBounds":bounds(np.column_stack([visible,np.zeros(len(visible))]))[:,:2].astype(int).tolist()}
                    per_frame[cam]+=1
            records.append({"stock":k,"oldName":row_by_id[k]["name"],"source":ob["object"],"module":ob["module"],
                "contactTrianglePairs":len(cuts),"rangesCm":bounds(points).round(2).tolist(),"sightlineSamples":len(tested),"exposed":seen})
    with (NATIVE/"K01-helm.glb").open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
    summary={"sourceSHA256":digest,"stockCount":len(original),"stockTriangles":sum(len(t) for t in original.values()),
             "stockScope":{k:row_by_id[k]["name"] for k in original},"reopenedMeshesUsed":list(set(original)&set(live)),
             "inputBroadPhaseShipLocalCm":[[417,-305,-15],[1080,305,300]],"sourcePartsAndTriangles":counts,
             "pairsInPhysicalContact":len(records),"withExposedContactSamples":sum(1 for r in records if r["exposed"]),
             "exposedPerCamera":per_frame,"cameraNames":list(cameras_),"records":records,
             "visibility":"Exact triangle-plane intersections. Mid-line/centroid of every contacting triangle pair tested from all eight viewpoints. Source and installed solid first-surface tests stop 0.025 cm before each witness; a visible mounting seam does not itself imply a silhouette error."}
    emit("retained-shell-contacts.json",summary)
    print("STOCK",len(original),"EXACT",summary["pairsInPhysicalContact"],"EXPOSED",summary["withExposedContactSamples"])
    for r in records:
        if r["exposed"]:print(r["stock"],r["oldName"],r["source"],list(r["exposed"]))


if __name__=="__main__":main()
