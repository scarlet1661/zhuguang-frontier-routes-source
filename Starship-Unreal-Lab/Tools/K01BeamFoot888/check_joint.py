"""Measure the contact against the receiving jamb using the reloaded FBX."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from foot import BASE,OUT,KEY,prior,site,stock,assembly
from K01HullJoints866 import clay
def depth(tree,x,z):
    h=tree.ray_cast((float(x),650.,float(z)),(0,-1,0),340)[0]
    return h.y if h else np.nan
def main():
    _,_,_,f,s,old=stock()
    keep=np.ones(len(f),bool);keep[old]=False
    jamb=prior.tree(f[keep])
    oldbeam=prior.tree(f[old]);mesh,_,_=prior.load(HERE.name,KEY)
    new=np.array(mesh.faces);mats=np.array(mesh.slots)
    count=json.loads((OUT/'construction.json').read_bytes())['unchanged']
    assert len(new)>count
    # Export can weld/reorder vertices inside a triangle. Compare the in-game
    # footprint of the seven shared section edges separately.
    g=prior.islands(new[:,:,:3]);cap=None;idx=None
    for group in np.unique(g):
        ids=np.flatnonzero(g==group);p=new[ids,:,:3]
        if abs(p[:,:,0].min()-131)<.002 and p[:,:,0].max()>900 and p[:,:,1].min()>200:
            idx=ids
            cap=p[np.max(abs(p[:,:,0]-131),axis=1)<.002];break
    assert idx is not None and len(cap)==7
    values=[]
    for q in cap:
        for i in range(11):
            for j in range(11-i):
                x,y,z=(q[0]*i+q[1]*j+q[2]*(10-i-j))/10.
                values.append(depth(jamb,x,z)-y)
    assert min(values)>.60
    assert max(values)<6.8
    old_exposure=[];new_exposure=[]
    for x,beam,distances in [(122.02,oldbeam,old_exposure),(131.02,prior.tree(new[idx]),new_exposure)]:
        for z in np.arange(27,39,.25):
            distances.append(depth(beam,x,z)-depth(jamb,x,z))
    assert min(old_exposure)>10 and max(new_exposure)<0
    rings=[]
    for meshdata in [f[old,:,:3],new[idx,:,:3]]:
        verts=meshdata.reshape(-1,3)
        ring=np.unique(verts[np.abs(verts[:,0]-217)<.003].round(2),axis=0)
        rings.append(ring)
    assert len(rings[0])==7 and np.array_equal(*rings)
    result=dict(capSamples=len(values),capDepthRangeCm=[round(float(min(values)),3),round(float(max(values)),3)],oldEndProudCm=round(float(max(old_exposure)),2),newEndProudCm=round(float(max(new_exposure)),2),sharedRingVertices=len(rings[0]),originalRailStartsCm=122,railStartsCm=131)
    (OUT/'contact.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
    parts,piv=assembly();folder=OUT/'review';folder.mkdir(exist_ok=True)
    for state in ('before','after'):
        if state=='after':parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
        clay.main((parts,piv),folder,solid=True,views=[
           (state+'-side',(1.59,-3.61,.51),(.10,-1.,.18),2.55),
           (state+'-oblique',(1.58,-3.59,.50),(-.55,-1.,.28),2.55)])
if __name__=='__main__':main()
