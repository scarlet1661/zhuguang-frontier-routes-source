"""Run in the R6 editable Blender scene. Record assembly and actual seated-view exposure."""
import json
import hashlib
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"fit"))
from wing_detail import build
from detail_measure import deck
import door_glass_clearance
from door_glass_clearance import EVIDENCE, bounds, box_distance, candidate_triangles, tree
from fit_window_returns import evaluated_triangles
from retained_shell_contacts import cameras


def main():
    door_glass_clearance.NATIVE=EVIDENCE.parent/"native-r6"
    group=build()
    input_obj={o["object"]:o for o in json.loads((EVIDENCE.parent/"native-r6/source-map.json").read_bytes())["objects"]}
    for ob in bpy.context.scene.objects:
        if ob.type in ("MESH","CURVE","FONT","SURFACE") and ob.name not in input_obj and ob.name not in group.objects:
            ob.hide_set(True)
    bpy.context.view_layer.update()
    reports={}
    scene=bpy.context.scene
    deps=bpy.context.evaluated_depsgraph_get()
    features={}
    for new in group.objects:
        tri=evaluated_triangles(new)
        features[new.name]=(bounds(tri),tree(tri))
        reports[new.name]={"triangles":len(tri),"shipCmBounds":bounds(tri).round(3).tolist(),"actualContacts":[],"views":{}}
    left_origin,left_basis=deck(-1)
    def port_coords(ue):
        return (ue*np.array([1,-1,1])-left_origin)@left_basis.T
    rub=next(o for o in group.objects if "palm runner" in o.name)
    rub_bound=bounds(port_coords(evaluated_triangles(rub)))
    moving_bound=1.e6
    moving_count=0
    for old,ts in candidate_triangles():
        if old["object"]=="throttle" or old["sourceParent"]=="throttle":
            local=port_coords(ts).reshape(-1,3)
            # The published crank uses one common transverse shaft. Sample support
            # points and subtract the maximum possible inter-sample displacement.
            cx,cz=8.4,110.75
            # Convex source bounds enclose every point while rotating the part.
            cb=bounds(local)
            corners=np.array([[x,y,z] for x in cb[:,0] for y in cb[:,1] for z in cb[:,2]])
            dv,dz=corners[:,1]-cx,corners[:,2]-cz
            uncertainty=np.hypot(dv,dz).max()*np.radians(.125)
            moving_count+=1
            for a in np.radians(np.linspace(-12,12,97)):
                swung=np.column_stack((corners[:,0],cx+dv*np.cos(a)-dz*np.sin(a),cz+dv*np.sin(a)+dz*np.cos(a)))
                moving_bound=min(moving_bound,box_distance(rub_bound,bounds(swung))-uncertainty)
        b=bounds(ts)
        for name,(bnew,spatial) in features.items():
            if box_distance(b,bnew)>.01:continue
            ix=spatial.overlap(tree(ts))
            if ix: reports[name]["actualContacts"].append({"source":old["object"],"crossingTriangles":len(ix)})
    cv=cameras()
    for camera in ("pilot-workspace","over-shoulder","bridge-three-quarter"):
        eye,right,up,forward,tan=cv[camera]
        for name,(b,_) in features.items():
            corners=np.array([[x,y,z] for x in b[:,0] for y in b[:,1] for z in b[:,2]])
            dirs=corners-eye
            projected=np.column_stack(((1+dirs@right/(dirs@forward*tan))*960,(1-dirs@up/(dirs@forward*tan*9/16))*540))
            lo=np.maximum(np.floor(projected.min(0)).astype(int)-1,0)
            hi=np.minimum(np.ceil(projected.max(0)).astype(int)+1,[1919,1079])
            coords=[]
            for y in range(lo[1],hi[1]+1,2):
                for x in range(lo[0],hi[0]+1,2):
                    dr=forward+tan*((x+.5)/960-1)*right+tan*(1-(y+.5)/540)*9/16*up
                    hit,_,_,_,obj,_=scene.ray_cast(deps,Vector(eye*[1,-1,1]),Vector(dr*[1,-1,1]).normalized())
                    if hit and obj.name==name:coords.append((x,y))
            if coords:
                reports[name]["views"][camera]={"firstHitPixelsSampledOn2x2Grid":len(coords),"pixels":np.array([np.min(coords,0),np.max(coords,0)]).tolist()}
    outf=EVIDENCE.parent/"craft";outf.mkdir(exist_ok=True)
    assert moving_count==12 and moving_bound>0
    for obj in group.objects:
        expected=obj.get("installed_on") or obj.parent.name
        assert {r["source"] for r in reports[obj.name]["actualContacts"]}=={expected},obj.name
    report={"objects":reports,"sampleFov":"1920x1080 exact authoring and player cameras, image centres on 2x2 grid",
            "originalPortThrottleSweep":{"movingObjects":moving_count,"degrees":[-12,12],"intervals":96,"continuousConservativeClearanceCm":round(moving_bound,3)},
            "fixedLeverClearanceCmEachSide":round((1.94-1.41)/2,3),"reusedMaterials":sorted({slot.material.name for o in group.objects for slot in o.material_slots})}
    with (door_glass_clearance.NATIVE/"K01-helm.glb").open("rb") as f:
        report["testedStockGLB"]=hashlib.file_digest(f,"sha256").hexdigest()
    (outf/"wing-controls-check.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False))


if __name__=="__main__":main()
