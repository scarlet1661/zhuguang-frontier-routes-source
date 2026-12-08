"""Form the existing side rub rails into a deeper wear face and a folded lower return."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail_stock import *
from fairing import clip

def curve(x,points):
    return np.interp(x,*np.asarray(points).T)

FORE_TOP=[(-149,43),(-129,67),(-56,70),(48,71),(122,73),(152,73),(191,73),(256,72),(365,71),(476,70),(574,69),(602,48),(654,47),(722,46),(785,45),(854,44)]
FORE_T=[(-149,.35),(-129,.91),(-56,1),(574,1),(602,.98),(654,.94),(722,.91),(785,.87),(854,.82)]
FORE_SPAN=[(122,0),(152,.78),(168,1),(545,1),(574,1),(602,.82),(654,.77),(745,.63),(802,0)]
AFT_TOE=[(-917,0),(-900,.65),(-879,1),(-802,1),(-772,.12),(-755,0)]
AFT_SPAN=[(-917,0),(-900,.78),(-880,1),(-224,1),(-197,.7),(-169,0)]

def warp(p,fore,side):
    x,y,z=p.T
    q=p.copy()
    if fore:
        top=curve(x,FORE_TOP)
        thick=curve(x,FORE_T)*44
        if side>0:
            top=np.where(x<152,np.interp(x,[122,152],[45,73]),top)
            thick=np.where(x<152,np.interp(x,[122,152],[.48,1])*44,thick)
        span=curve(x,FORE_SPAN) if side>0 else curve(x,[(-149,0),(-129,.75),(-107,1),*FORE_SPAN[2:]])
        v=np.clip((z-top+thick)/thick,0,1)
        # A broader crown reflects the ceiling; the vertical impact land stays
        # square, with a narrower tucked-under shadow below its lower arris.
        q[:,2]+=span*curve(v,[(0,-6.),(.20,-5.),(.72,12.),(1,9.)])
        if side>0:
            q[:,0]+=curve(x,[(122,0),(152,31),(191,26),(300,0)])
    else:
        span=curve(x,AFT_SPAN)
        toe=curve(x,AFT_TOE)
        v=np.clip((z+40.)/49.,0,1)
        # The longer aft heel sits below the cowl. Its angled underside runs
        # back into the straight service-bay sill before the working opening.
        q[:,2]+=span*((1-v)*-6.-25.*toe*np.clip((-z-20.)/20.,0,1))
    return q

def subdivide(face,stations):
    pieces=[face]
    for x in stations:
        split=[]
        for p in pieces:
            if p[:,0].min()+.002<x<p[:,0].max()-.002:
                split.extend(clip(p,0,x,sign) for sign in [-1,1])
            else:split.append(p)
        pieces=split
    for p in pieces:
        for j in range(1,len(p)-1):
            q=p[[0,j,j+1]]
            if np.linalg.norm(np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3]))>1.e-5:yield q

def main():
    results={};inventory={}
    for key in CASES:
        mesh,row,uv,f,s,group=islands(key)
        fore=key==KEY
        targets=[]
        for g in np.unique(group):
            ix=np.flatnonzero(group==g);pts=f[ix,:,:3]
            lo=pts.min((0,1));hi=pts.max((0,1));length=hi[0]-lo[0]
            if fore:
                if length>550 and 65<hi[2]<75 and lo[2]>0 and hi[0]<920 and 0 in s[ix]:targets.append(ix)
            elif (length>650 and -45<lo[2]<-30 and 7<hi[2]<14 and hi[0]<-130) or (set(s[ix])=={5} and -24<lo[2]<-20 and -7<hi[2]<-3):targets.append(ix)
        assert len(targets)==(2 if fore else 3),(key,len(targets))
        mask=np.zeros(len(f),bool);mask[np.concatenate(targets)]=True
        out=prior.io.Surface();out.faces=list(f[~mask]);out.slots=list(s[~mask])
        # The fore pressing already has transverse stations through both bends.
        # Only the long flat shoulder needs new stations for its angled heel.
        splits=[] if fore else sorted(set(v[0] for v in AFT_TOE+AFT_SPAN))
        for ix in targets:
            side=np.sign(f[ix[0],0,1])
            pieces=[];slots=[]
            for i in ix:
                for tri in subdivide(f[i],splits):
                    pieces.append(tri);slots.append(s[i])
            arr=np.array(pieces);pos=arr[:,:,:3].reshape(-1,3).copy()
            # Carry the original split normals through the local deformation;
            # original UVs and hazard paint stay attached across every cut.
            d=.018
            jac=np.stack([(warp(pos+e*d,fore,side)-warp(pos-e*d,fore,side))/(2*d) for e in np.eye(3)],axis=2)
            assert np.linalg.det(jac).min()>.55
            ns=np.linalg.solve(jac.transpose(0,2,1),arr[:,:,3:6].reshape(-1,3,1))[:,:,0]
            arr[:,:,:3]=warp(pos,fore,side).reshape(-1,3,3)
            arr[:,:,3:6]=(ns/np.maximum(np.linalg.norm(ns,axis=1,keepdims=True),1.e-9)).reshape(-1,3,3)
            out.faces.extend(arr);out.slots.extend(slots)
        prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[key]=np.array(row['pivotCm'])
        results[key]=prior.io.register(key,out,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
        inventory[key]=dict(source=CASES[key],unchangedTriangles=int((~mask).sum()),oldBeamTriangles=int(mask.sum()),newBeamTriangles=len(out.faces)-int((~mask).sum()))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=results),indent=2))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'geometry.json').write_text(json.dumps(inventory,indent=2))
if __name__=='__main__':main()
