"""Measure both rooted ends, body width and standoff using the actual unmodified components."""
from pathlib import Path
import json, sys
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import r10_entry_handhold as act

source=Path(bpy.data.filepath)
gr=act.build()
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
rail=next(o for o in gr.objects if o.name.startswith("Entry |"))
def coords(o):
    return [o.matrix_world@v.co for v in o.data.vertices]
def cast(obj,origin,direction):
    o=obj.evaluated_get(dg);m=o.matrix_world;iv=m.inverted()
    ok,p,_,_=o.ray_cast(iv@Vector(origin),(iv.to_3x3()@Vector(direction)).normalized())
    return m@p if ok else None
nodes={}
for tag,z in (("lower",131.20),("upper",196.65)):
    pad=next(o for o in gr.objects if o.name.startswith(tag))
    pad_front=cast(pad,(560,190,z),(0,1,0))
    rail_end=cast(rail,(560,235,z),(0,-1,0))
    assert pad_front is not None and rail_end is not None
    wall=[cast(bpy.data.objects[n],(560,175,z),(0,1,0)) for n in
          ("Sidewall | pierced continuous inner web.001","Hull lining | CockpitWallReturnLeft")]
    wall=min(p.y for p in wall if p is not None)
    nodes[tag]=dict(wallY=wall,frontY=pad_front.y,handleEndY=rail_end.y,
                    rootsIntoSaddleCm=round(rail_end.y-pad_front.y,4))
    assert .10<nodes[tag]['rootsIntoSaddleCm']<1.0,nodes[tag]
owner=[o for o in bpy.data.objects if o.name.startswith(("Chart wallet |","Folio |")) and o.type=="MESH"]
dist=[]
for z in range(148,181,2):
    shaft=cast(rail,(560,235,z),(0,-1,0))
    assert shaft is not None
    for o in owner:
        other=cast(o,(560,shaft.y+.0001,z),(0,1,0))
        if other is not None: dist.append(other.y-shaft.y)
low=min(p.y for p in coords(rail))
handline=[p for p in coords(rail) if 149<p.z<178]
r=dict(source=str(source),originalActor=act.OLD_ACTOR,oldVisualOnly=True,materialCount=len({m.name for o in gr.objects for m in o.data.materials}),
       objects=[o.name for o in gr.objects],cropRegistration={"pixel":[1720,345],"originalHitShipCm":[561.16,-204.86,171.04]},
       lowerUpper=nodes,minimumChartWalletToGripCm=min(dist),seatAisleEdgeOldY=204.55644130706787,seatAisleEdgeNewY=low,
       centralGripDiameterCm=[max(p.x for p in handline)-min(p.x for p in handline),max(p.y for p in handline)-min(p.y for p in handline)])
assert r['minimumChartWalletToGripCm']>4 and low>=r['seatAisleEdgeOldY'],r
out=Path(sys.argv[sys.argv.index('--')+1]);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(r,indent=2),encoding='utf8');print(r,flush=True)
