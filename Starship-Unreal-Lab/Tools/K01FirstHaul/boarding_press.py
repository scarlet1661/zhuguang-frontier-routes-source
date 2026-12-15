"""Boarding flight, developed from the active H86 production bindings.

Keep the maker's attachment coordinates. Orient each closed sub-part on its
own: a mirrored actuator and the two caps of one spindle can disagree. All
vertices end up in one of the original mesh frames or a surveyed lower pin.
"""
from collections import defaultdict
from pathlib import Path
import json,hashlib,math,sys
import numpy as np
from kiln import HERE,OUT,load,digest,issue
import lookout as g

LOT=HERE.parents[2]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-airframe-31'
OBJ=LOT/'build/parts'
MESHES={'part_00328','part_00348','part_00449','part_00452'}
NAMES=MESHES|{'A31_'+side+'_Rail'+suffix for side in 'LR' for suffix in ('Grip','Upright0','Upright1','Boss0','Boss1')}

def identity():
    return {**{f:digest(HERE/f) for f in ('boarding_press.py','locks_import.py','kiln.py','lookout.py')},
            'manifest':digest(OBJ/'manifest.json'),'bindings':digest(LOT/'proposal/bindings_nodes.json')}

def verify_source():
    r=load(LOT/'receipt.json')
    assert r['ticket']=='ZG-K01-FIRSTHAUL-AIRFRAME-31' and not r['installed'] and not r['clientVerified']
    lines=(LOT/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines()
    files={r[66:].strip().replace(chr(92),'/'):r[:64].lower() for r in lines if r}
    for rel in ['build/parts/manifest.json','proposal/bindings_nodes.json','data/mount.json','receipt.json','check/results.json']:
        assert digest(LOT/rel)==files[rel],rel
    m=load(OBJ/'manifest.json')
    for n in NAMES:
        assert files['build/parts/'+n+'.obj']==m[n]['sha256']==digest(OBJ/(n+'.obj'))
    return identity()

def read_source(name,item):
    f=OBJ/(name+'.obj')
    assert digest(f)==item['sha256']
    lines=f.read_text('utf8').splitlines()
    v=np.array([[float(n) for n in x.split()[1:]] for x in lines if x.startswith('v ')])
    a=np.array([[int(n)-1 for n in x.split()[1:]] for x in lines if x.startswith('f ')])
    assert v.shape==(item['triangles']*3,3) and np.array_equal(a.ravel(),np.arange(len(v)))
    return v[a]

def area(tri):
    return np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])

def upright(tri):
    vertex,faces=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    faces=faces.reshape(-1,3)
    # The inside seat of the short boss is flush against the cheek. Its rib
    # collapses to one plane. Strip zero width edges AND the two coincident lids.
    flat=np.linalg.norm(area(tri),axis=-1)<1e-7
    faces=faces[~flat]
    _,key,count=np.unique(np.sort(faces,axis=-1),axis=0,return_inverse=True,return_counts=True)
    assert count.max()<=2
    faces=faces[count[key.ravel()]==1]
    def links(ids):
        edges=defaultdict(list)
        for i,t in enumerate(ids):
            for a,b in zip(t,np.roll(t,-1)):
                edges[(min(a,b),max(a,b))].append((i,a<b))
        return edges
    adj=defaultdict(list)
    for e,pair in links(faces).items():
        assert len(pair)==2,(e,len(pair))
        (i,A),(j,B)=pair
        adj[i].append((j,A==B));adj[j].append((i,A==B))
    flip={};parts=[]
    for n in range(len(faces)):
        if n in flip:continue
        ids=[n];flip[n]=False
        for i in ids:
            for j,rev in adj[i]:
                sense=flip[i]^rev
                if j in flip:assert flip[j]==sense
                else:flip[j]=sense;ids.append(j)
        part=faces[ids].copy()
        turn=[flip[j] for j in ids]
        part[turn]=part[turn,::-1]
        shell=vertex[part]
        volume=(area(shell)*shell[:,0]).sum()/6
        assert abs(volume)>.0001
        if volume<0:part=part[:,::-1]
        parts.append(part)
    oriented=np.vstack(parts)
    assert all(a!=b for (_,a),(_,b) in links(oriented).values())
    return vertex[oriented],len(parts),int(flat.sum()),len(tri)-len(oriented)-int(flat.sum())

def rolled(side):
    # R45 formed return at both ends. Keep the hand line, post centres,
    # bottom of each tip and 42 mm tube envelope. Remove internal end caps.
    y=side*76.
    line=[(-29.5,-9.,0.,1.),(-29.5,-4.5,0.,1.)]
    for theta in np.linspace(math.pi,math.pi/2,13)[1:]:
        c,s=math.cos(theta),math.sin(theta)
        line.append((-25+4.5*c,-4.5+4.5*s,s,-c))
    line+=[(-19.,0.,1.,0.),(19.,0.,1.,0.),(25.,0.,1.,0.)]
    for theta in np.linspace(math.pi/2,0,13)[1:]:
        c,s=math.cos(theta),math.sin(theta)
        line.append((25+4.5*c,-4.5+4.5*s,s,-c))
    line.append((29.5,-9.,0.,-1.))
    rings=[]
    for x,z,u,v in line:
        rings.append(np.array([[x-v*2.1*math.sin(a),y+2.1*math.cos(a),z+u*2.1*math.sin(a)] for a in np.arange(32)*math.pi/16.]))
    triangles=[]
    for a,b in zip(rings,rings[1:]):
        for i,j in zip(range(32),np.roll(np.arange(32),-1)):
            triangles.extend([[a[i],b[i],b[j]],[a[i],b[j],a[j]]])
    for row in (rings[0],rings[-1]):
        for i in range(32):triangles.append([row[i-1],row[i],row.mean(0)])
    return np.asarray(triangles).round(6)

def head_land(side):
    # The 12 mm foot of the low pin exactly reaches the eye plane. Form
    # that foot with a raised circular crown, rather than stacking an eye
    # of zero thickness on it. Keep full material above the pin bore.
    x=90.
    profile=[(x-4.5,-4.5),(x+4.5,-4.5),(x+4.5,3.5)]
    profile+=[(x+2.4*math.cos(a),2.5+2.4*math.sin(a)) for a in np.linspace(.34*math.pi,.66*math.pi,9)]
    profile.append((x-4.5,3.5))
    p,q=[np.array([[u,y*side,v] for u,v in profile]) for y in (70.,71.2)]
    body=[]
    for i in range(len(p)):
        body.extend([[p[i-1],p[i],q[i]],[q[i-1],p[i-1],q[i]]])
    for row in [p,q]:
        for i in range(2,len(row)):body.append([row[0],row[i-1],row[i]])
    return np.asarray(body)

def mesh(points):
    # UE centimetres to right-handed glTF Y-up. Compute normals on the final
    # surface. Average small turns without rolling the cut faces of a bracket.
    tri=points[:,::-1,:][:,:,[0,2,1]]*.01
    face=area(tri);unit=face/np.linalg.norm(face,axis=-1,keepdims=True)
    u,idx=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    fan=defaultdict(set)
    for i,k in enumerate(idx.ravel()):fan[k].add(i//3)
    verts=np.zeros((len(tri)*3,8),dtype=np.float32)
    verts[:,:3]=tri.reshape(-1,3)
    for k,fs in fan.items():
        p=u[k]
        faces=sorted(fs)
        shared=np.unique(np.round(unit[faces],5),axis=0)
        for i in faces:
            same=shared@(unit[i])>.881
            norm=shared[same].mean(0);norm/=np.linalg.norm(norm)
            assert norm@unit[i]>.86
            row=i*3+int(np.where(idx.reshape(-1,3)[i]==k)[0][0])
            verts[row,3:6]=norm
            verts[row,6:]=np.delete(p,np.abs(unit[i]).argmax())*2.
    return verts,np.arange(len(verts),dtype=np.uint32)

def packet():
    entries=load(OBJ/'manifest.json')
    assert set(entries)==NAMES
    slots=['mat_0032','mat_0034']
    out=g.File([dict(name=s,pbrMetallicRoughness=dict(baseColorFactor=c,metallicFactor=.52,roughnessFactor=.41))
        for s,c in zip(slots,([.13,.18,.21,1],[.24,.3,.32,1]))])
    plan={};report={}
    for name in sorted(entries):
        data=entries[name]
        raw=read_source(name,data)
        grip=name.endswith('Grip')
        final=rolled(-1 if '_L_' in name else 1) if grip else raw
        arr,shells,flat,twin=upright(final)
        assert (flat,twin)==((26,22) if name.endswith("Boss0") else (0,0)),(name,flat,twin)
        if name.endswith('Boss0'):
            # 12 faces of the old flat foot, 40 pin and 48 cap.
            assert raw.shape==(148,3,3) and shells==3 and len(arr)==100
            rebuilt=np.concatenate([head_land(-1 if '_L_' in name else 1),raw[-88:]])
            arr,shells,a,b=upright(rebuilt)
            assert a==b==0 and shells==3
        vertices,indices=mesh(arr)
        slot=data['slot']
        key='SM_Stair_'+name
        out.attach(key,mesh=out.mesh(key,[(slots.index(slot),vertices,indices)]))
        bounds=[arr.min((0,1)).tolist(),arr.max((0,1)).tolist()]
        before=np.array([raw.min((0,1)),raw.max((0,1))])
        drift=float(np.max(abs(np.asarray(bounds)-before)))
        assert drift<(.12 if grip else .0001),(name,drift)
        report[name]=dict(bodies=shells,zeroArea=flat,duplicate=twin,extentChangeCm=drift)
        plan[key]=dict(bounds=bounds,materials=[slot],triangles=len(indices)//3)
    return out.bytes(),plan,report

def cook():
    identity0=verify_source()
    data,plan,stats=packet()
    sha=hashlib.sha256(data).hexdigest()
    def setup(host):
        (host/'wharf.glb').write_bytes(data)
        (host/'wharf.json').write_text(g.js(plan),'utf8')
        task=host/'folding_step.py'
        s=(HERE/'locks_import.py').read_text('utf-8')
        assert s.count('/Game/FirstHaulLocks')==1
        task.write_text(s.replace('/Game/FirstHaulLocks','/Game/FirstHaulAccess'),'utf8')
        return task
    mark='boarding-'+sha[:12]
    assert identity0==identity()
    issue(mark,977,'FirstHaulAccess','FIRST_HAUL_LOCKS',identity,setup,tuple(plan),dict(assets=plan,glb=sha,repair=stats))
    receipt=load(OUT/mark/'receipt.json')
    assert receipt['inputs']==identity0 and receipt['glb']==sha and receipt['assets']==plan
    g.write(OUT/'boarding-current.json',g.js(dict(key=mark,glb=sha,assets=plan)))
    print(mark,len(plan),sum(x['triangles']for x in plan.values()))

if __name__=='__main__':
    if sys.argv[1:] == ['cook']:cook()
    else:
        data,plan,r=packet()
        print(len(plan),sum(x['triangles']for x in plan.values()),r['A31_L_RailBoss0'],r['A31_L_RailGrip'])
