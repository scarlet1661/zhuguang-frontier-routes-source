"""Validate the retained parts, visible 03/04 junctions, and the original side shot."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector


HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
sys.path.insert(0,str(LAB/'Tools/K01Cowl834'))
import roof_probe as probe
M=probe.measure
FBX=M.prior.fbx
OLD=LAB/'Tools/K01ShellMatch830/shoulder'
BASE=json.loads((OLD/'manifest.json').read_bytes())['parts']

def installed():
    rows,parts=M.scene()
    for name in ('K01Cowl833','K01Cowl834','K01Cowl835'):
        folder=LAB/'Tools'/name/'model'
        for k,d in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
            parts[k]=FBX.batch_models(folder/d['fbx'])[k]
    return rows,parts

def verify_retained(key,old,current):
    m=BASE[key]
    groups=list(m['featureTriangles'].items())
    idx=np.cumsum([len(FBX.triangles(old))-sum(n for _,n in groups),*[n for _,n in groups]])
    a,b=FBX.triangles(old),FBX.triangles(current)
    ci=0;report={}
    for g in [1,2,3,4,6]:
        aa=a[idx[g]:idx[g+1]]; bb=b[ci:ci+len(aa)]; ci+=len(aa)
        maxerr=float(np.max(np.abs(old['V'][old['corners'][aa]]-current['V'][current['corners'][bb]])))*100
        if maxerr>.001:
            # The exporter canonicalizes winding after the Y axis flip.
            av=old['V'][old['corners'][aa]];bv=current['V'][current['corners'][bb]]
            perm=((av[:,:,None,:]-bv[:,None,:,:])**2).sum(3).argmin(2)
            bb=np.take_along_axis(bb,perm,axis=1)
            maxerr=float(abs(av-current['V'][current['corners'][bb]]).max())*100
        uvError=max(float(abs(old['UV'][k][aa]-current['UV'][k][bb]).max()) for k in old['UV'])
        assert np.array_equal(old['mat'][idx[g]:idx[g+1]],current['mat'][ci-len(aa):ci])
        assert maxerr<.001 and uvError<1e-5,(key,g,maxerr,uvError)
        report[groups[g][0]]=dict(triangles=len(aa),positionErrorCm=maxerr,uvError=uvError)
    return report

def view_image(tree,cam):
    x0,y0,x1,y1=407,398,838,650
    colors={'K01_Sage':[146,151,129],'K01_SageFrame':[119,127,103],
        'K01_PanelPaint':[213,203,177],'K01_Ivory':[213,203,177],
        'K01_CastSlate':[85,84,81],'K01_Plenum':[34,36,37],'K01_Graphite':[45,47,45],
        'K01_TrimSteel':[143,147,146],'K01_SafetyOchre':[189,143,63],
        'mat_0239':[126,167,176],'mat_0237':[81,104,99]}
    img=np.full((y1-y0,x1-x0,3),42,dtype=np.uint8)
    tags=np.full((y1-y0,x1-x0),'',dtype=object)
    for y in range(y0,y1):
        for x in range(x0,x1):
            pt,n,i,_=tree[0].ray_cast(Vector(cam.eye),Vector(cam.ray(x+.5,y+.5)))
            if i is None:continue
            key,sl,tri=tree[1][i]
            tags[y-y0,x-x0]=f'{key}:{sl}'
            shade=.64+.44*max(0,n.dot(Vector((-.31,.33,.89))))
            img[y-y0,x-x0]=np.clip(np.array(colors.get(sl,[130,133,127]))*shade,0,255).astype(np.uint8)
    return img,tags

def forward_apron(scene,cam):
    """Count the exposed door-side fold between the frame and the roof vent."""
    from collections import Counter
    hits=Counter()
    for y in range(459,525):
        for x in range(770,839):
            d=Vector(cam.ray(x+.5,y+.5))
            pt,_,i,_=scene[0].ray_cast(Vector(cam.eye),d)
            if pt is None:
                continue
            if -330<pt.x<-165 and 329.2<pt.y<431 and pt.z>170:
                hits[str(scene[1][i][1])]+=1
    assert hits['K01_PanelPaint']>0 and set(hits)=={'K01_PanelPaint','K01_SageFrame'},hits
    return dict(hits)


def run():
    manifest=json.loads((HERE/'manifest.json').read_bytes())['parts']
    rows,before=installed(); after=before.copy(); retained={}
    for key,entry in manifest.items():
        after[key]=FBX.batch_models(HERE/entry['fbx'])[key]
        retained[key]=verify_retained(key,before[key],after[key])
    trees=[M.tree(rows,v) for v in (before,after)]
    cam=M.Camera('boarding')
    frames,tags=zip(*(view_image(t,cam) for t in trees))
    joined=np.concatenate(frames,axis=0)
    (HERE/'side-read.ppm').write_bytes(f'P6\n{joined.shape[1]} {joined.shape[0]}\n255\n'.encode()+joined.tobytes())
    seam={}
    for x,target in [(510,480),(565,483),(645,486),(690,487)]:
        vals=[]
        for data in tags:
            col=data[:,x-407]
            ii=np.flatnonzero((col=='part_02488:K01_Sage') & (np.arange(len(col))>56))
            vals.append(None if not len(ii) else int(ii.max()+398))
        seam[x]=dict(reference=target,before=vals[0],after=vals[1])
    guard=[]
    for x in range(465,810,2):
        for y in range(478,620,2):
            if tags[0][y-398,x-407] and not tags[1][y-398,x-407]:
                guard.append([x,y])
    report=dict(hashes={k:m['sha256'] for k,m in manifest.items()},
                preserved=retained,sideLidLowerEdgeY=seam,
                zoneInteriorNewBackground=guard,forwardDoorToRoofFinish=forward_apron(trees[1],cam))
    print(json.dumps(report,indent=2));(HERE/'check.json').write_text(json.dumps(report,indent=2),encoding='utf8')

if __name__=='__main__':run()
