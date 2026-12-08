"""Sample actual visible heel/sole surfaces against the four dock high-bay light centres."""
from pathlib import Path
import json
import sys
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from retained_shell_contacts import NATIVE, EVIDENCE, SOURCE, cameras, native_triangles, tree, emit

Y=np.array([1,-1,1])

def main():
    scene=bpy.context.scene
    selection=json.loads((NATIVE/"source-map.json").read_bytes())["objects"]
    selected={r["object"] for r in selection}
    for ob in scene.objects:
        if ob.type in ("MESH","CURVE","FONT","SURFACE") and ob.name not in selected:ob.hide_set(True)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    names=json.loads((EVIDENCE/"retained-shell-contacts.json").read_bytes())["stockScope"]
    glass_ids={"part_01821","part_01822","part_01823"}
    rows=[r for r in json.loads((SOURCE/"import-manifest.json").read_bytes())["parts"] if r["id"] in names or r["id"] in glass_ids]
    originals=native_triangles(rows)
    glass={k:tree(originals.pop(k)) for k in glass_ids}
    for k,lod in json.loads((EVIDENCE.parents[1]/"Cabin608/native/reopen.json").read_bytes()).items():
        if k in originals:
            row=next(r for r in rows if r["id"]==k);q=lod["lods"][0]
            originals[k]=np.asarray(q["positions"])[np.asarray(q["indices"]).reshape(-1,3)]+row["origin"]
    native_bvh=tree(np.concatenate(list(originals.values())))
    tri_ids=np.repeat(list(originals),[len(m) for m in originals.values()])
    eye,right,up,forward,tan=cameras()["heels"]
    lights=[[x,y,2090] for x in [-1800,1800] for y in [-1100,1100]]
    samples=[]
    for desc,uv in [("port heel slide",(300,575)),("starboard heel slide",(935,585)),
                    ("port pedal tread",(315,340)),("starboard pedal tread",(965,350))]:
        for dx,dy in [(0,0),(-16,-10),(16,10)]:
            uv_=(uv[0]+dx,uv[1]+dy)
            dr=forward+tan*((uv_[0]+.5)/640-1)*right+tan*(1-(uv_[1]+.5)/360)*9/16*up
            hit,where,n,_,obj,_=scene.ray_cast(deps,Vector(eye*Y),Vector(dr*Y).normalized())
            assert hit,uv_
            origin=np.asarray(where)*Y;normal=np.asarray(n)*Y
            checks=[]
            for l in lights:
                ray=np.asarray(l)-origin;length=np.linalg.norm(ray);ray/=length
                start=origin+ray*.08
                stone=native_bvh.ray_cast(Vector(start),Vector(ray),length)
                original_id=tri_ids[stone[2]] if stone[2] is not None else None
                # Display LCD glass and clear covers can be passed by the lighting ray.
                start_=start.copy()
                for _ in range(16):
                    did,p,_,face,thing,_=scene.ray_cast(deps,Vector(start_*Y),Vector(ray*Y),distance=length)
                    if not did:break
                    dist=float(np.linalg.norm(np.asarray(p)*Y-start))
                    mat=thing.material_slots[thing.data.polygons[face].material_index].material if thing.type=="MESH" and len(thing.material_slots)>0 and face<len(thing.data.polygons) else None
                    if not mat or not any(word in mat.name.lower() for word in ("glazing","glass","transparent","laminate")):break
                    start_=np.asarray(p)*Y+ray*.15
                new_dist=dist if did else length
                old_dist=float(stone[3]) if original_id else length
                panes=[]
                for panel,pane in glass.items():
                    ix=pane.ray_cast(Vector(start),Vector(ray),length)
                    if ix[2] is not None:panes.append((panel,round(float(ix[3]),2)))
                checks.append({"lightCm":l,"normalDot":round(float(normal@ray),4),
                               "glassCrossingCm":panes,
                               "firstOpaque":thing.name if new_dist<old_dist else (str(original_id) if original_id is not None else None),
                               "firstOpaqueDistanceCm":round(min(new_dist,old_dist),2) if min(new_dist,old_dist)<length else None,
                               "firstCandidate":thing.name if did else None,"firstRetained":str(original_id) if original_id is not None else None,
                               "retainedDistanceCm":round(old_dist,2) if original_id else None})
            samples.append({"surface":desc,"source":obj.name,"pixel":uv_,"shipCm":origin.round(3).tolist(),"lights":checks})
    result={"locationBasis":"Ship-local at K01 dock/zero rotation; illumination centres as supplied for the hangar.",
            "glass":"Original three glass removed from solid BVH, transparent candidate covers passed through.",
            "rays":len(samples)*4,"blocked":sum(1 for s in samples for q in s["lights"] if q["firstOpaque"]),
            "perSample":samples}
    emit("footwell-high-bay-visibility.json",result)
    print(result["blocked"],"/",result["rays"],[(s["source"],[(q["firstOpaque"],q["firstRetained"]) for q in s["lights"]]) for s in samples[::3]])


if __name__=="__main__":main()
