"""Continue the actual inboard hem of each nozzle hood into the central tail casing."""
from collections import defaultdict
import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scene import BASE,BODY,OUT,prior
from K01EngineShell872.model.build import divide
CUT=-1094.
WIDTH=67.
TRAVEL=np.linspace(0.,WIDTH,15)

def formed(p,side,d):
    # The open edge continues the crown's incoming transverse slope. A shallow
    # saddle levels out before its last centimetres enter the tail pressing.
    x,y,z=p
    w=np.clip((-1093.-x)/48.,0.,1.)
    return np.array([x-(.018*d+.00162*d*d)*w, y-side*d,
                     z-.394*d+.0040*d*d])
def normal(p,side,d,tangent,reference):
    across=(formed(p,side,d+.01)-formed(p,side,d-.01))/.02
    along=(formed(p+tangent*.01,side,d)-formed(p-tangent*.01,side,d))/.02
    n=prior.unit(np.cross(along,across))
    return n if np.dot(n,reference)>0 else -n

def extend(mesh,spec,side):
    fs=np.asarray(mesh.faces);p=fs[:,:,:3];mats=list(spec['slotAssets'])
    ivory=mats.index('K01_Ivory');graphite=mats.index('K01_Graphite')
    y=p[:,:,1]*side
    outward=prior.unit(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]))
    wall=(np.array(mesh.slots)==ivory)&(outward[:,1]*side<-.83)&(y.min(1)>314.35)&(y.max(1)<318.1)&(p[:,:,0].min(1)<CUT)&(p[:,:,0].max(1)>-1144.1)&(p[:,:,2].min(1)>224.)
    out=prior.io.Surface();cut=[];edges=defaultdict(list)
    for tr,slot,use in zip(mesh.faces,mesh.slots,wall):
        if not use:out.add(tr,slot);continue
        inside,rest=divide(tr,CUT-tr[:,0])
        if rest is not None:out.add(rest,slot)
        if inside is None:continue
        cut.append(inside)
        for a,b in zip(inside,np.roll(inside,-1,axis=0)):
            key=tuple(sorted([tuple(a[:3].round(3)),tuple(b[:3].round(3))]))
            edges[key].append((a[:3],b[:3]))
    assert cut and max(map(len,edges.values()))<=2
    perimeter=[value[0] for value in edges.values() if len(value)==1]
    def vertex(q,n,orientation):
        uv=q[orientation]/70.
        return np.r_[q,n,uv,uv]
    # All exposed sides share the same stations; the terminal face is buried
    # in the tail shell. The existing crown, nozzle and inspection face stay put.
    counts=defaultdict(int)
    for start,end in perimeter:
        middle=(start+end)*.5
        if abs(end[0]-start[0])<.002:
            kind='aft' if middle[0]<-1143.9 else 'fore'
            ref=np.array([-1 if kind=='aft' else 1.,0,0])
            bands=[(0.,1.,ivory)];axes=[1,2]
            if kind=='aft':
                # Reuse the white hem and the graphite lower return.
                if start[2]>end[2]:start,end=end,start
                level=239.-.68*12.5
                s=float(np.clip((level-start[2])/(end[2]-start[2]),0.,1.))
                bands=[(0.,s,graphite),(s,1.,ivory)]
        else:
            top=np.interp(middle[0],[-1144.,-1102.,-1001.],[239.,268.,273.])
            kind='crown' if middle[2]>top-5. else 'lining'
            ref=np.array([0.,0.,1. if kind=='crown' else -1.])
            bands=[(0.,1.,ivory if kind=='crown' else graphite)];axes=[0,1]
        for low,high,slot in bands:
            if high-low<.00001:continue
            a=start+(end-start)*low;b=start+(end-start)*high;t=prior.unit(b-a)
            for d,e in zip(TRAVEL,TRAVEL[1:]):
                rows=[vertex(formed(q,side,j),normal(q,side,j,t,ref),axes) for q,j in ((a,d),(b,d),(b,e),(a,e))]
                out.add(rows,slot)
                counts[kind]+=2
    for tr in cut:
        cap=tr.copy()
        cap[:,:3]=[formed(pt,side,WIDTH) for pt in tr[:,:3]]
        out.add(cap,ivory)
    assert all(k in counts for k in ('aft','fore','crown','lining')),(side,counts)
    return out,dict(oldEndPolygons=len(cut),boundarySegments=len(perimeter),addedFaces=dict(counts))
def main():
    mesh,spec,uv=prior.load(BASE,BODY);audit={}
    for side in (1,-1):
        mesh,audit[str(side)]=extend(mesh,spec,side)
    prior.io.HERE=HERE;prior.io.ASSET=spec['asset'].split('/Meshes/')[0];prior.io.ORIGINS[BODY]=np.array(spec['pivotCm'])
    row=prior.io.register(BODY,mesh,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:row}},indent=2))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'forming.json').write_text(json.dumps(audit,indent=2))
    print(audit)
if __name__=='__main__':main()
