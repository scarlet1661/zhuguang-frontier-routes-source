"""Re-form the two existing presses. Keep their crowns, openings and outer joints."""
from pathlib import Path
import json
import subprocess
import sys
from hashlib import sha256
import numpy as np

here=Path(__file__).resolve().parent
lab=here.parents[1]
evidence=lab/"Automation/Evidence"
source=evidence/"K01Spine983/model"
out=evidence/here.name/"model"
section=[(0,0),(1.9,-.14),(4.65,-1.18),(10.2,-7.36),(13.6,-8.10),(14.55,-8.18)]
part="part_02484"
sc=lab.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
sys.path.insert(0,str(sc/"candidate-port-section-p0/source"))
import k1_fbx as f

def read_mesh(directory):
    row=json.loads((directory/"hatches.json").read_bytes())
    file=directory/row["fbx"]
    assert sha256(file.read_bytes()).hexdigest()==row["sha256"]
    mesh=f.batch_models(file,{part})[part]
    triangles=mesh["corners"].reshape(-1,3)
    points=(mesh["V"]*[100,-100,100]+row["pivot"])[triangles]
    return row, mesh, points

def closed_skin(mesh,pts,slot):
    # Classify the triangles of the depression separately on each cover. Outer paint at z=0
    # and every latch, nozzle, apron and body section remain in the comparison set.
    y=np.abs(pts[:,:,1]);x=pts[:,:,0]
    plane=344.8-.163*(y-230)-.013*(x-196)-13.8*(pts[:,:,1]<0)
    dz=pts[:,:,2]-plane
    return ((x.min(1)>=258-.001)&(x.max(1)<=460+.001)&(y.min(1)>=168-.001)&(y.max(1)<=228+.001)&
            (mesh["mat"]==slot)&(dz.min(1)<-.0001)&(dz.max(1)<=.001))

def clearance(points,sign):
    # Vertical rays through the flat bottom and its entire folded rim.
    tri=points[(points[:,:,0].max(1)>=258)&(points[:,:,0].min(1)<=460)&
               ((points[:,:,1]*sign).max(1)>=168)&((points[:,:,1]*sign).min(1)<=228)]
    a,b,c=tri.transpose(1,0,2);u=b-a;v=c-a
    den=u[:,0]*v[:,1]-u[:,1]*v[:,0];den[abs(den)<1e-9]=np.nan
    smallest=1e9;count=0
    for x in np.arange(259.3,460.,4.):
        for y in np.arange(169.1,228.,3.5):
            q=np.array([x,y*sign])-a[:,:2]
            s=(q[:,0]*v[:,1]-q[:,1]*v[:,0])/den
            t=(u[:,0]*q[:,1]-u[:,1]*q[:,0])/den
            hit=(s>=0)&(t>=0)&(s+t<=1)
            z=np.sort((a[:,2]+s*u[:,2]+t*v[:,2])[hit])
            h=344.8-.163*(y-230)-.013*(x-196)-13.8*(sign<0)
            if not len(z) or z[-1]>=h-.01:continue
            assert len(z)>=2 and z[-1]>=h+section[-1][1]-.002
            smallest=min(smallest,z[-1]-z[-2]);count+=1
    assert smallest>2.0 and count>650,(sign,smallest,count)
    return dict(samples=count,minimumVerticalClearanceCm=round(float(smallest),2))

def main():
    cmd=[sys.executable,"-X","utf8",str(here.parent/"K01Spine983/hatches.py"),"--out",str(out)]
    for width,height in section:cmd.extend(["--section",str(width),str(height)])
    subprocess.run(cmd,check=True)
    old_row,old,before=read_mesh(source);row,mesh,after=read_mesh(out)
    assert old_row["slotAssets"]==row["slotAssets"] and old["slots"]==mesh["slots"]
    slot=mesh["slots"].index("K01_Ivory")
    changed=closed_skin(mesh,after,slot)
    prev=closed_skin(old,before,slot)
    assert changed.sum()>800 and prev.sum()>800
    # Re-tessellation can introduce extra coplanar cut points in the crown's edge slivers.
    # All non-press faces retain their original ordered corner positions and UVs.
    assert np.array_equal(before[~prev],after[~changed])
    assert np.array_equal(old["mat"][~prev],mesh["mat"][~changed])
    assert np.array_equal(old["N"].reshape(-1,3,3)[~prev],mesh["N"].reshape(-1,3,3)[~changed])
    assert all(np.array_equal(uv.reshape(-1,3,2)[~prev],mesh["UV"][name].reshape(-1,3,2)[~changed]) for name,uv in old["UV"].items())
    folded=after[changed].reshape(-1,3);witnesses=[]
    for side,y in ((-1,216.),(1,216.),(-1,175.)):
        nearest=np.argmin(np.linalg.norm(folded[:,:2]-[355.,side*y],axis=1))
        witnesses.append((folded[nearest]-row["pivot"]).tolist())
    row.update(baseSha256=old_row["sha256"],orientationWitnessesLocalCm=witnesses)
    (out/"hatches.json").write_text(json.dumps(row,indent=2))
    result=dict(source=old_row["sha256"],sectionCm=section,unchangedTriangles=int((~changed).sum()),
                clearance={str(s):clearance(after,s) for s in (-1,1)})
    (out/"fold.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
if __name__=="__main__":main()
