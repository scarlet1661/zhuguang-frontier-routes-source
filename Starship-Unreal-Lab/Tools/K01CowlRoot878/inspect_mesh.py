"""Compare the retracted hood edge with the independent tail and nozzle surfaces."""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembly,receiver,prior,site,OUT,BODY,BASE,HERE
from K01HullJoints866 import clay
from K01CowlInboard877.contact import tri_key

def mesh_check(parts,piv):
    original=np.array(prior.load(BASE,BODY)[0].faces)[:,:,:3]
    final=np.array(prior.load(HERE.name,BODY)[0].faces)[:,:,:3]
    result={}
    for side,nozzle in [(1,'part_02476'),(-1,'part_02475')]:
        def region(f):
            x,y,z=f.transpose(2,0,1);y=y*side
            return (y.max(1)>245)&(y.min(1)<315.2)&(x.max(1)<-1010)&(x.min(1)>-1172)&(z.min(1)>175)&(z.max(1)<340)
        before=original[region(original)];after=final[region(final)]
        keys={tri_key(t) for t in before}
        changed=np.array([t for t in after if tri_key(t) not in keys])
        tree=prior.tree(changed)
        tail,_,_=receiver(side)
        sleeve,_=site.make_tree({nozzle:parts[nozzle]},piv)
        contact=len(tree.overlap(tail));ring=len(tree.overlap(sleeve))
        assert contact and not ring,(side,contact,ring)
        # At fixed stations across the joint measure the maximum aft projection
        # in the band occupied by the old hem and its replacement.
        depths={}
        for name,faces in [('before',before),('after',after)]:
            skin=prior.tree(faces);profile={}
            for y in (270,275,280,285,290,300,305,310):
                protrusion=[]
                for z in np.arange(207.25,254.,.5):
                    origin=(-1350,side*y,z)
                    p=skin.ray_cast(origin,(1,0,0))[0];q=tail.ray_cast(origin,(1,0,0))[0]
                    if p and q:protrusion.append(max(q.x-p.x,0.))
                if protrusion:profile[y]=round(max(protrusion),2)
            depths[name]=profile
        result[side]=dict(projectionCm=depths,tailTriangleContacts=contact,nozzleTriangleContacts=ring)
    (OUT/'root-contact.json').write_text(json.dumps(result,indent=2))
    print(result,flush=True)

if __name__=='__main__':
    parts,piv=assembly(True)
    mesh_check(parts,piv)
    views=[('near',(-11.19,-3.00,2.32),(-1,-.62,.69),2.78),('axial',(-11.36,0,2.20),(-1,.035,.32),12.5)]
    dest=OUT/'review/after';dest.mkdir(parents=True,exist_ok=True)
    clay.main((parts,piv),dest,solid=True,views=views)
