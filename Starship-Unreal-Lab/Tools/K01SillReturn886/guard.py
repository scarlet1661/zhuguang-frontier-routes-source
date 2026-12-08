from pathlib import Path
import json,sys
import numpy as np
from mathutils import Vector
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'K01SillClip885/model'))
from clearance import depth,setup,scene,site,KEY,prior,OUT
from K01HullJoints866 import clay
OUT=P.parents[1]/'Automation/Evidence'/P.name

def main():
    _,_,_,F,S,mask,frame,stock=setup()
    parts,piv=scene();before,labels=site.make_tree(parts,piv)
    raw=site.fbx.batch_models(P/'model'/(KEY+'.fbx'),{KEY})[KEY];parts[KEY]=raw
    after,names=site.make_tree(parts,piv)
    f,row,uv=prior.load(P.name,KEY)
    fixed=prior.tree(np.array(f.faces)[np.isin(f.slots,[7,8,0])])
    cam=site.measure.Camera('boarding')
    # Look specifically at image rays that had a legacy surface in front of
    # the physical face of the pressing. Rays outside its perimeter are exempt.
    result={};occ={'part_01838','part_01839','part_02460','part_02461','part_02462','part_02463','part_02464','part_02465'}
    worst=[]
    for side in [-1,1]:
        exposed=remaining=0;distances=[];old_depth=[]
        for x in np.arange(850.125,912.,.5):
            for z in np.arange(91.125,154.,.5):
                a,b=depth(frame,x,z,side),depth(stock,x,z,side)
                if a is None or b is None or not 0<=b-a<=5.:continue
                old_depth.append(b-a)
                exposed+=1
                af=depth(fixed,x,z,side)
                if af is None:raise AssertionError((x,z))
                distances.append(af-b)
                if af<b:remaining+=1;worst.append([side,x,z,af-b])
        result[str(side)]=dict(oldShellThrough=exposed,stillThrough=remaining,minClearanceCm=min(distances),maxOldThroughCm=max(old_depth))
    tests=[];still=[]
    for x in np.arange(1384.,1423.,.5):
        for y in np.arange(590.,623.,.5):
            ray=cam.ray(x+.25,y+.25)
            h,_,i,_=before.ray_cast(cam.eye,ray)
            fh=frame.ray_cast(cam.eye,ray)[0]
            if h is None or fh is None or labels[i][0] not in occ or (fh-h).length>6.:continue
            if not 0<=np.dot(np.asarray(fh)-np.asarray(h),ray):continue
            tests.append((x,y));h,_,j,_=after.ray_cast(cam.eye,ray)
            if j is None or names[j][:2] not in [(KEY,'K01_PressFrame'),(KEY,'K01_WindowSeal'),(KEY,'K01_Ivory')]:still.append([x,y,names[j][:2] if j is not None else None])
    stats=dict(sides=result,oldObscuredScreenSamples=len(tests),stillObscuredScreenSamples=len(still),examples=still[:8])
    print(stats,'worst',sorted(worst,key=lambda t:t[-1])[:4],flush=True)
    (OUT/'clearance.json').write_text(json.dumps(stats,indent=2))
    if '--clay' in sys.argv:
        dest=OUT/'review';dest.mkdir(exist_ok=True)
        # Keep the previous two camera transforms for a genuine model comparison.
        clip={k:r for k,r in parts.items() if np.max(r['V'][:,0]*100+piv[k][0])>640}
        clay.main((clip,piv),dest,solid=True,views=[('three-quarter',(8.87,-2.19,1.05),(.56,-1.,.28),6.75),
                    ('front',(9.35,-.48,.57),(1.,-.49,.24),7.7)])
    assert len(tests)>100 and not still and all(d['stillThrough']==0 for d in result.values())
if __name__=='__main__':main()
