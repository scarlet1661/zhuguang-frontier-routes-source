"""Distinguish the raised rear door bezel from the recessed casing behind it."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlRoot878.scene import assembly,prior,site,BODY
from K01CowlInboard877.contact import tri_key
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name

def frame_faces(mesh,spec,side):
    f=np.asarray(mesh.faces);x,y,z=f[:,:,:3].transpose(2,0,1);y=y*side
    # The proud ivory rim lies aft of the backing wall. Restrict the sample
    # to its outer corner, excluding the central service panel and its hardware.
    return f[(np.array(mesh.slots)==list(spec['slotAssets']).index('K01_Ivory'))&
             (x.min(1)<-1140)&(y.min(1)<268)&(y.max(1)>240)&
             (z.min(1)<280)&(z.max(1)>164)&(x.max(1)<-1100)]
def nearby(f):
    x,y,z=f[:,:,:3].transpose(2,0,1);y=np.abs(y)
    return (x.min(1)>-1172)&(x.max(1)<-1040)&(y.min(1)>237)&(y.max(1)<319)&(z.min(1)>166)&(z.max(1)<306)

def run():
    org,spec,_=prior.load('K01CowlCrown876',BODY)
    of=np.asarray(org.faces)
    old_keys={tri_key(t[:,:3]) for t in of[nearby(of)]}
    frame=[prior.tree(frame_faces(org,spec,s)) for s in [1,-1]]
    cam=site.measure.Camera('stern')
    parts,piv=assembly()
    sleeves=[site.make_tree({n:parts[n]},piv)[0] for n in ['part_02476','part_02475']]
    res={}
    for name in ('K01CowlInboard877','K01CowlRoot878',HERE.name):
        mesh,spec,_=prior.load(name,BODY);f=np.asarray(mesh.faces);whole=prior.tree(f)
        active=np.array([t for t in f[nearby(f)] if tri_key(t[:,:3]) not in old_keys])
        joints=[]
        for j,s in enumerate([1,-1]):
            hood=prior.tree(active[s*active[:,:,1].mean(1)>0])
            pairs=hood.overlap(frame[j]);nozzle=hood.overlap(sleeves[j])
            # First-visible-surface test in registered 1080p stern view. Count
            # directly adjoining arch/bezel pixels, distinct from contacts hidden by backing.
            mask=np.zeros((70,100),np.uint8)
            if s==1:
                for row in range(mask.shape[0]):
                    for col in range(mask.shape[1]):
                        ray=cam.ray(677+col+.5,574+row+.5)
                        w=whole.ray_cast(cam.eye,ray)[3]
                        if w is None:continue
                        for group,t in [(1,frame[j]),(2,hood)]:
                            d=t.ray_cast(cam.eye,ray)[3]
                            if d is not None and abs(d-w)<.018:
                                mask[row,col]=group;break
            edges=[]
            for dx,dy in [(0,1),(1,0)]:
                a=mask[:70-dy,:100-dx];b=mask[dy:,dx:]
                rr,cc=np.where(((a==1)&(b==2))|((a==2)&(b==1)))
                edges.extend(zip((cc+677).tolist(),(rr+574).tolist()))
            joints.append(dict(bezelTriangleContacts=len(pairs),nozzleTriangleContacts=len(nozzle),
                               visibleBezelToHoodPixelEdges=len(edges) if s==1 else None,
                               edgeBox=[min(q[i] for q in edges) for i in (0,1)]+[max(q[i] for q in edges) for i in (0,1)] if edges else None))
        res[name]=joints
    baseline=res['K01CowlInboard877'];now=res[HERE.name]
    assert all(j['bezelTriangleContacts']>0 and j['nozzleTriangleContacts']==0 for j in now),now
    assert now[0]['visibleBezelToHoodPixelEdges']>=baseline[0]['visibleBezelToHoodPixelEdges']>0,(baseline,now)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'visible-frame-contact.json').write_text(json.dumps(res,indent=2))
    print(res,flush=True)

if __name__=='__main__':run()
