"""Cook one instance template, sourced from the exact web geometry.
The same local axes, door centres, normals, material names and sockets
apply to all sectors. Only the live berth needs dynamic hall furniture.
"""
from kiln import issue,HERE,OUT,digest,load
import numpy as np
import lookout as l
import json,sys
SOURCE="crossing126"
NAMES={'SM_Annex':['spine','terminal','transfer','portA','portB','portC','storeA','storeB','storeC'],
       'SM_Baffle':['machining','exitL','exitR','beacon'],
       'SM_HavenDock':['chamber'],'SM_HavenHall':['exchange'],'SM_KitIssue':['kit'],
       'SM_Traveller':['traveller'],'SM_Retainer':['retainer'],
       'SM_Left':['entryL'],'SM_Right':['entryR']}
def packet():
    info={}
    parts,points,_=l.library(info,SOURCE)
    from quay_factory import prepared
    parts.update(prepared())
    assert np.array_equal(points,np.array([[0.,-88.,0.],[0.,0.,0.],[0.,88.,0.]]))
    # Interchange maps GLB metres to [X,Z,Y]*100, web uses [Y,Z,-X].
    # An exact quarter-turn, not negative scale, keeps the face winding.
    f=l.File(l.paint(SOURCE))
    outputs={}
    for name,groups in NAMES.items():
        prims=[];used=[]
        for k,code in enumerate(l.SLOTS):
            verts=[];faces=[];size=0
            for g in groups:
                for j,a,idx in parts[g]:
                    if k!=j:continue
                    V=a[:,[2,1,0,5,4,3,6,7]].copy()
                    V[:,0]*=-1;V[:,3]*=-1
                    points3=V[idx.reshape(-1,3),:3].astype(np.float64)
                    area=np.linalg.norm(np.cross(points3[:,1]-points3[:,0],points3[:,2]-points3[:,0]),axis=1)
                    bad=~np.isfinite(area)|(area<=1e-10)
                    if bad.any():raise ValueError(('bad shell cells',g,code,bad.sum(),points3[bad][0].tolist()))
                    faces.append(idx+size)
                    verts.append(V);size+=len(V)
            if size:
                prims.append((k,np.concatenate(verts),np.concatenate(faces)))
                used.append(code)
        pts=np.concatenate([a[:,[0,2,1]] for _,a,i in prims])*100
        outputs[name]=dict(triangles=sum(len(i)//3 for _,a,i in prims),
           bounds=[pts.min(0).tolist(),pts.max(0).tolist()],materials=used)
        f.attach(name,mesh=f.mesh(name,prims))
    return f.bytes(),outputs

def run():
    raw,plan=packet()
    import hashlib
    sha=hashlib.sha256(raw).hexdigest()
    def prepare(host):
        (host/'wharf.glb').write_bytes(raw)
        (host/'wharf.json').write_text(l.js(plan),'utf8')
        task=host/'locks_import.py'
        task.write_bytes((HERE/'locks_import.py').read_bytes())
        return task
    def attest():
        return dict(glb=sha,**support())
    mark='locks-'+sha[:12]
    issue(mark,979,'FirstHaulLocks','FIRST_HAUL_LOCKS',attest,prepare,tuple(NAMES),
          dict(assets=plan,glb=sha,code=digest(HERE/'observatory.inl')))
    receipt=load(OUT/mark/'receipt.json')
    assert receipt['inputs']==attest()
    l.write(OUT/'locks-current.json',l.js(dict(key=mark,inputs=inputs(),assets=plan)))
    print(mark,sum(s['triangles']for s in plan.values()))

def support():
    return {p:digest(HERE/p) for p in ('locks.py','locks_import.py','kiln.py')}
def inputs():
    from quay_factory import HALL,TENDER,KIT,KIT_LOT
    from cradles import ART
    signed=digest(ART/'candidate-firsthaul-bridge-26/source/bridge.py')
    assert HALL==signed
    assert TENDER==digest(ART/'candidate-firsthaul-tender-27/source/tender.py')
    assert KIT==digest(ART/("candidate-firsthaul-"+KIT_LOT)/"source/steward.py")
    return dict(hall=signed,tender=TENDER,kit=KIT,**support(),**{p:digest(HERE/p) for p in
                ('quay_factory.py','haven_gate.inl','transfer_stack.inl','shipwright.inl','footrail.py','sunrise.py','keel.inl','horizon.py')},**{p:digest(HERE/p)for p in ('observatory.inl','quay_soffit.inl','gate_cast.inl','promenade_source.py','lookout_dump.inl','lookout.py','scalehouse.inl','orbital_pier.inl','feeder.inl','traffic_study.py')},
                base=digest(OUT/(SOURCE+'-fixture')/'selection/WayfarerHangarSigns.cpp'))
if __name__=='__main__':run()
