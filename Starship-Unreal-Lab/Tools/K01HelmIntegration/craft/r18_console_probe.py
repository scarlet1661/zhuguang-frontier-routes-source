"""Trace representative installed player-camera sight lines to the native cockpit's authored surfaces."""
from pathlib import Path
import sys,json,math
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent; ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'
sys.path.insert(0,str(here.parent/'fit'));import door_glass_clearance as fit
fit.NATIVE=ev/'native-r17'
port='craft-r16/shipping/haven/1080';main='craft-r11/shipping/helm/haven/1080';hands='craft-r9/shipping/helm/haven/1080'
cases=[(main,'pilot-workspace-clean',[(69,790),(269,645),(284,750),(1596,660),(1731,849),(1247,878),(1295,932),(1065,326),(645,303),(1619,422),(369,442),(1560,570)]),(port,'port-screen-pillar',[(790,645),(890,550),(1010,550),(950,780),(890,850),(1030,325),(423,647),(910,660),(1140,765)]),(hands,'port-hand-clean',[(756,640),(935,690),(1516,623),(473,845),(1282,655)])]
import re
def tuple3(t):return np.asarray(list(map(float,re.findall(r'=([-+.\d]+)',t))))
rays={}
for folder,view,points in cases:
    meta=next(s for s in json.loads((ev/folder/'phase-108.json').read_bytes())['presentationMetrics']['samples'] if s['view']==view);eye=tuple3(meta['eye']);px,ya,_=np.deg2rad(tuple3(meta['rotation']));f=np.asarray([np.cos(px)*np.cos(ya),np.cos(px)*np.sin(ya),np.sin(px)]);r=np.asarray([-np.sin(ya),np.cos(ya),0]);u=np.cross(f,r);sc=960/np.tan(np.deg2rad(meta['fov']*.5))
    for x,y in points:rays[view+' '+str((x,y))]=(eye,fit.unit(f+(x+.5-960)/sc*r+(540-y-.5)/sc*u))
hits={k:[] for k in rays}
for obj,tris in fit.candidate_triangles():
    bb=fit.bounds(tris);tree=None
    for k,(ey,v) in rays.items():
        lo,hi=np.minimum((bb[0]-ey)/v,(bb[1]-ey)/v),np.maximum((bb[0]-ey)/v,(bb[1]-ey)/v)
        if max(lo.max(),0)>hi.min():continue
        if tree is None:tree=fit.tree(tris)
        pt,n,idx,dd=tree.ray_cast(Vector(ey),Vector(v))
        if pt is None:continue
        off=0
        for mat,st,count in obj['primitiveRanges']:
            off+=count
            if idx<off:break
        hits[k].append((round(dd,3),obj['object'],mat,[round(x,2) for x in pt]))
out={k:sorted(v)[:3] for k,v in hits.items()};folder=ev/'craft-r18/inspection';folder.mkdir(exist_ok=True,parents=True);(folder/'console-camera-surfaces.json').write_text(json.dumps(out,indent=1));print('\n'.join(f'{k} {v[:1]}' for k,v in out.items()))
