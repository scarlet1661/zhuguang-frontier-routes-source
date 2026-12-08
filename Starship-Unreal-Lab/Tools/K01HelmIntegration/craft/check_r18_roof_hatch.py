"""Check the frozen crown panel against the K01 ceiling and its own mounting plate."""
import json
import pathlib
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from r18_roof_hatch import RETIRED

def tree(obj):
    coords=[obj.matrix_world@p.co for p in obj.data.vertices]
    faces=[list(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(coords,faces),coords,faces

def hit(geom,x,y):
    pos=geom[0].ray_cast(Vector((x,y,231)),Vector((0,0,1)),20)[0]
    if pos is None:
        raise ValueError(("No crown surface",x,y))
    return pos.z

parts={o.name:tree(o) for o in bpy.context.scene.objects if o.name.startswith("Crown access |")}
by_suffix=lambda suffix:next(v for k,v in parts.items() if k.endswith(suffix))
skin=by_suffix("two recessed pulls")
frame=by_suffix("compression bead")
roof=tree(bpy.data.objects["Hull lining | Cockpit_n00141_roof_1"])
ceiling=hit(roof,550,20)
lands=[hit(skin,x,y) for x,y in ((523,2),(544,5),(540,-8),(554,25))]
wells=[hit(skin,563,y) for y in (-22,22)]
beads=[hit(skin,532,y) for y in (-17,17)]
edge=[hit(frame,x,4) for x in (498.0,498.5,499.0)]
# Interference is reported by region, because a captive fitting seats in its host.
boundary=frame[0].overlap(skin[0])
contact_faces=set(b for _,b in boundary)
contact_vertices=[skin[1][v] for b in contact_faces for v in skin[2][b]]
report={
    "stockVisualsRetired":RETIRED,"outerCeilingZcm":ceiling,"normalLandsZcm":lands,
    "drawnCupDepthCm":[round(z-lands[0],3) for z in wells],"beadRiseCm":[round(lands[0]-z,3) for z in beads],
    "rolledOuterFlangeZcm":edge,"oldLowestZcm":237.5,"lowestNewZcm":min(z.z for _,pts,_ in parts.values() for z in pts),
    "highestCupReverseZcm":max(z.z for z in skin[1] if 555<z.x<571 and abs(z.y)>15),
    "frameLidContactFaceCentres":[[round(t,3) for t in sum((skin[1][i] for i in skin[2][j]),Vector())/len(skin[2][j])] for j in sorted(contact_faces)],
    "forwardAndCentralLandsDisjoint":all(z.x<508 and 18<abs(z.y)<25 for z in contact_vertices)}
out=here.parents[2]/"Automation/Evidence/K01HelmIntegration/craft-r18/inspection/crown-clearance.json"
out.write_text(json.dumps(report,indent=2),encoding="utf8")
print({k:v for k,v in report.items() if not isinstance(v,list) or len(v)<5})
if not (.85<min(report["drawnCupDepthCm"])<1.05 and .45<min(report["beadRiseCm"])<.58
        and ceiling-report["highestCupReverseZcm"]>.15 and report["lowestNewZcm"]>239.9
        and report["forwardAndCentralLandsDisjoint"]):
    raise ValueError("Roof landing, release pocket or visible perimeter has an unexpected intersection")
