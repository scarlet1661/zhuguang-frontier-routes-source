"""Map play-view witnesses onto the candidate and the retained K01 pressure shell."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
EV=LAB/"Automation/Evidence/K01HelmIntegration"
sys.path.insert(0,str(HERE.parent/"fit"))
from visible_overlap import stock_trees,first


def run():
    src=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
    retire=set(json.loads((EV/"native-r12/shipping-flightdeck.json").read_bytes())["retire"])
    # The three transparencies are deliberately excluded from the colour-ray
    # trace. The independent clearance check includes their native triangles.
    rows=[r for r in src if r["id"] not in retire and r["id"] not in ("part_01821","part_01822","part_01823")
          and r["boundsMax"][0]>550 and r["boundsMin"][0]<1050 and r["boundsMin"][2]<240
          and r["boundsMax"][2]>0 and r["boundsMax"][1]>-310 and r["boundsMin"][1]<310]
    old=stock_trees(rows)[1]
    names={o["object"] for o in json.loads((EV/"native-r12/source-map.json").read_bytes())["objects"]}
    for o in bpy.context.scene.objects:
        if (o.name not in names or o.hide_render or not o.visible_camera or
            o.name.startswith(("Transparency |","Side transparency |"))):
            o.hide_set(True)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    deps=bpy.context.evaluated_depsgraph_get()
    origin=Vector((556.21,-138.65,167.70))
    fwd=(Vector((646.19,-167.98,135.40))-origin).normalized()
    right=fwd.cross(Vector((0,0,1))).normalized()
    up=right.cross(fwd).normalized()
    tan=math.tan(math.radians(40.9/2))
    pts=[]
    for yy in (.09,.18,.28,.38,.50,.63,.78,.91):
        for xx in (.34,.41,.47,.53,.58,.64):
            direction=(fwd+right*(2*xx-1)*tan+up*(1-2*yy)*tan*1740/1862).normalized()
            raw,od=first(old,origin,direction)
            ok,pt,_,_,obj,_=scene.ray_cast(deps,origin,direction)
            sd=(pt-origin).length if ok else float("inf")
            if od<sd:
                hit=origin+direction*od
                part=raw
            elif ok:
                hit=pt
                part=obj.name
            else:
                hit=None
                part=""
            pts.append([xx,yy,part,list(map(lambda t:round(t,1),hit)) if hit is not None else None])
    print("PIXELS\n"+"\n".join(str(v) for v in pts))
    wanted={"part_01838","part_01839","part_02243","part_01798","part_01791","part_02287",
            "part_02460","part_02461","part_02462","part_02463","part_02464","part_02465","part_02466"}
    shell=stock_trees([r for r in src if r["id"] in wanted])[1]
    print("SHELL x | z: absY/part")
    for x in (640,665,680,700,720,740,755,775,790,810,835,858,880,904):
        row=[]
        for z in (37,65,83,94,101,106,111,118,127,141):
            p=Vector((x,-145,z));d=Vector((0,-1,0))
            n,l=first(shell,p,d)
            if not n:
                row.append((z,None))
            else:
                row.append((z,round(abs((p+d*l).y),1),n[5:]))
        print(x,row)


if __name__=="__main__":
    run()
