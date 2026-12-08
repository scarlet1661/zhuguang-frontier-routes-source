"""Trace specific pixels of the paired Shipping photographs into actual console and hull geometry."""
from pathlib import Path
import json
import math
import sys

import numpy as np
from mathutils import Vector

tools=Path(__file__).resolve().parent
sys.path.insert(0,str(tools))
import door_glass_clearance as fit

native=fit.NATIVE
art=native.parent
rev=native.name.removeprefix('native-')
section=np.array([[520.,-238.,-20.],[963.,238.,253.]])
def inside(bounds):
    return not fit.box_distance(bounds,section)

manifest=json.loads((fit.SOURCE/'import-manifest.json').read_bytes())['parts']
runtime=json.loads((fit.SOURCE/'runtime-bindings.json').read_bytes())['actors']
visible={row['actor'] for row in runtime if row['kind']=='visual'}
retired=set(json.loads((native/'shipping-flightdeck.json').read_bytes())['retire'])
parts=[p for p in manifest if p['id'] in visible-retired and
       p['id'] not in fit.WINDSCREENS and inside([p['boundsMin'],p['boundsMax']])]
stock=fit.native_triangles(parts)
origins={p['id']:p['origin'] for p in parts}
for key,latest in json.loads((fit.EVIDENCE.parents[1]/'Cabin608/native/reopen.json').read_bytes()).items():
    if key in stock:
        mesh=latest['lods'][0]
        stock[key]=np.asarray(mesh['positions'])[np.asarray(mesh['indices']).reshape(-1,3)]+origins[key]
geo=[(k,k,t) for k,t in stock.items()]
geo.extend((ob['object'],ob['module'],t) for ob,t in fit.candidate_triangles() if inside(fit.bounds(t)))
# Each ray seeks the nearest surface, including the backs of panels. It measures depth; the actual photographs decide visibility.
rays=[(876,356),(888,417),(885,511),(917,616),(944,742),(988,844),(890,924),(891,1020)]
report={}
for sign,side in ((1,'starboard-screen-pillar'),(-1,'port-screen-pillar')):
    eye=np.array([556.21,sign*138.65,167.70])
    forward=np.array([646.19,sign*167.98,135.40])-eye
    forward/=np.linalg.norm(forward)
    right=np.cross([0,0,1],forward);right/=np.linalg.norm(right)
    up=np.cross(forward,right)
    points=[(x if sign>0 else 1919-x,y) for x,y in rays]
    hits=[None for _ in points]
    dirs=[]
    for x,y in points:
        tangent=math.tan(math.radians(57)/2)
        v=forward+tangent*((x+.5-960)*right-(y+.5-540)*up)/960
        dirs.append(v/np.linalg.norm(v))
    for name,group,t in geo:
        bb=fit.bounds(t)
        if sign>0 and bb[1,1]<120 or sign<0 and bb[0,1]>-120:
            continue
        interval=[(bb-eye)/d for d in dirs]
        possible=[i for i,ends in enumerate(interval) if np.max(np.min(ends,axis=0))<=np.min(np.max(ends,axis=0))
                  and np.min(np.max(ends,axis=0))>0]
        if not possible: continue
        tree=fit.tree(t)
        for i in possible:
            pt,_,index,distance=tree.ray_cast(Vector(eye),Vector(dirs[i]),600.)
            if pt is not None and (not hits[i] or hits[i]['depthCm']>distance):
                hits[i]=dict(part=name,assembly=group,depthCm=distance,pointCm=list(pt))
    report[side]=[dict(pixel=p,hit=h) for p,h in zip(points,hits)]
dest=art/'craft-r14'/'native-front-sections.json' if rev=='r14' else art/'craft-r13'/rev/'front-sections.json'
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps(report,indent=1),encoding='utf8')
for k,v in report.items():print(k,[(r['pixel'],r['hit']['part'] if r['hit'] else None) for r in v])
