"""Check the exported workstand independently. Takes the checked local asset directory."""
from pathlib import Path
import base64, hashlib, json, math, re, struct, sys, zlib
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'Automation/Work/firsthaul-mill-355'))
import manifold3d as m

def source_data(asset):
    raw=(asset/'wall.glb').read_bytes()
    manifest=json.loads((asset/'source.json').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==manifest['glb']=='26e3686c70c589f821adf64da6f96489a942aa6f6564bd0418592f6fa303e45f'
    magic,version,total,length=struct.unpack_from('<4sIII',raw)
    assert magic==b'glTF' and version==2 and total==len(raw)
    doc=json.loads(raw[20:20+length])
    def pull(i):
        a=doc['accessors'][i]
        v=doc['bufferViews'][a['bufferView']]
        d={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        assert not v.get('byteStride') and not a.get('byteOffset')
        return np.frombuffer(raw,d,offset=28+length+v['byteOffset'],count=v['byteLength']//np.dtype(d).itemsize)
    [task]=[n for n in doc['meshes'] if n['name']=='SM_BenchTask']
    glb={}
    for p in task['primitives']:
        name=doc['materials'][p['material']]['name']
        pts=pull(p['attributes']['POSITION']).reshape(-1,3)[:,[0,2,1]].astype(np.float64)*100.
        glb[name]=pts[pull(p['indices'])].reshape(-1,3,3)
    return manifest,glb

def decode(asset):
    manifest,glb=source_data(asset)
    # Validate the packed representation actually mounted in the player.
    blob=(HERE/'bench100.inl').read_text('utf-8')
    parts=re.findall(r'\{TEXT\("(\w+)"\),(\d+),(\d+)\}',blob.split('constexpr int Bytes')[0])
    encoded=''.join(re.findall(r'^TEXT\("([A-Za-z0-9+/=]+)"\)',blob,re.M))
    data=zlib.decompress(base64.b64decode(encoded,validate=True))
    assert len(data)==1095698 and len(parts)==len(glb)==11
    n=0
    def delta(k):
        nonlocal n
        pair=np.frombuffer(data,np.uint8,count=k*2,offset=n).reshape(2,k)
        n+=k*2
        return (pair[0]+256*pair[1].astype(np.int64)).cumsum()&65535
    def same(tri):
        # Rotation preserves winding, reversal does not.
        c=np.ascontiguousarray(tri,dtype='<i4').view('V12').reshape(-1,3)
        keys=[(bytes(a),bytes(b),bytes(d)) for a,b,d in c]
        return sorted(min((a,b,d),(b,d,a),(d,a,b)) for a,b,d in keys)
    peak=0.
    for mat,nv,ni in parts:
        nv=int(nv);ni=int(ni)
        p=np.stack([delta(nv) for _ in range(3)],axis=1)
        normals=np.frombuffer(data,np.int8,count=nv*3,offset=n).reshape(3,nv)
        axis=np.frombuffer(data,np.uint8,count=nv,offset=n+nv*3)
        assert axis.max()<3 and np.all(np.take_along_axis(normals,axis[None,:],axis=0)!=0)
        n+=4*nv
        residual=np.frombuffer(data,np.int8,count=nv*3,offset=n).reshape(3,nv).T.astype(np.int64)
        n+=nv*3
        indices=delta(ni)
        base=np.array([-980.,-182.,0.]);step=np.array([.005,.0056,.005])
        t=(base*16384+np.floor(p*step*16384+.5)+residual)[indices].reshape(-1,3,3)
        q=np.rint(glb[mat].round(4)*16384)
        assert same(t)==same(q),mat
        peak=max(peak,float(np.abs(glb[mat]-q/16384.).max()))
        glb[mat]=q/16384.
        assert np.array_equal(glb[mat].astype(np.float32),glb[mat])
    assert n==len(data) and peak<.000081
    surfaces={}
    for label,(mesh,material,i,n) in manifest['catalog'].items():
        if mesh!='SM_BenchTask':continue
        title=label.split(' | ')[-1]
        assert title not in surfaces
        surfaces[title]=glb[material][i:i+n]
    assert len(surfaces)==374 and sum(map(len,surfaces.values()))==49024
    return surfaces,peak

def solids(items):
    out={}
    for name,t in items.items():
        points,idx=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
        idx=np.ascontiguousarray(idx.reshape(-1,3),dtype=np.uint64)
        a=m.Manifold(m.Mesh64(np.ascontiguousarray(points),idx))
        if a.volume()<0:
            a=m.Manifold(m.Mesh64(np.ascontiguousarray(points),np.ascontiguousarray(idx[:,::-1])))
        assert a.status()==m.Error.NoError and a.volume()>0,(name,a.status(),a.volume())
        out[name]=a
    return out

def review(folder):
    raw,peak=decode(Path(folder))
    parts=solids(raw)
    bb={k:np.array(v.bounding_box()) for k,v in parts.items()}
    links={k:set() for k in bb}
    threshold=.01 # 0.1 mm contact allowance in the GLB
    peak_overlap=0.
    for key,box in bb.items():
        for other,b in bb.items():
            if other>=key:continue
            gap=np.maximum(box[:3],b[:3])-np.minimum(box[3:],b[3:])
            if gap.max()>threshold:continue
            if gap.max()<0:
                vol=(parts[key]^parts[other]).volume()
                assert abs(vol)<.0005,(key,other,vol)
                peak_overlap=max(peak_overlap,abs(vol))
            if parts[key].min_gap(parts[other],.2)<=threshold:
                links[key].add(other)
                links[other].add(key)
    queue=[k for k,b in bb.items() if b[2]<=1.7 or b[0]<=-969.95]
    anchored=set(queue)
    while queue:
        additions=links[queue.pop()]-anchored
        anchored.update(additions);queue.extend(additions)
    assert len(anchored)==len(bb),sorted(set(bb)-anchored)
    posts=[q for k,q in parts.items() if k.startswith('post ')]
    result=[]
    assert len(posts)>=4
    for door,y,sign in ((1,97.8,-1),(2,181.2,1)):
        group=[q for k,q in parts.items() if k.startswith('locker door '+str(door))]
        assert len(group)>=4
        pivot=np.array([-939.,y,0.])
        # Clearance for every angle, including those between the 1° samples.
        # Distance to fixed geometry can change by no more than the greatest
        # displacement of any point of the moving door from its nearest sample.
        radius=max(float(np.linalg.norm(q.reshape(-1,3)[:,:2]-pivot[:2],axis=1).max())
                   for k,q in raw.items() if k.startswith('locker door '+str(door)))
        pad=2*radius*math.sin(math.radians(.25))+.011
        best=200.;peak_angle=0
        for deg in range(111):
            for piece in group:
                moving=piece.translate(-pivot).rotate((0,0,sign*deg)).translate(pivot)
                for member in posts:
                    b=np.array(moving.bounding_box());a=np.array(member.bounding_box())
                    if (np.maximum(a[:3],b[:3])-np.minimum(a[3:],b[3:])).max()>best:continue
                    d=moving.min_gap(member,best)
                    if d<best:best,peak_angle=d,deg
        assert best>pad and best<200., (door,best,pad)
        result.append(dict(door=door,parts=len(group),closest_degrees=peak_angle,
                           min_sample_cm=round(best,4),lower_bound_cm=round(best-pad,4)))
    marks={}
    for k,b in bb.items():
        if k in ('isolator dial','driver grip','tong insulator 1','mallet head','work light lens',
                  'key 1 forging','service plate','locker door 1','tool board panel','hopper 2'):
            marks[k]=np.r_[b[3],(b[1:3]+b[4:])/2].round(3).tolist()
    print(json.dumps(dict(parts=len(parts),triangles=49024,alignedByMaterialAndWinding=True,maxAxisErrorCm=peak,
        contactToleranceCm=threshold,unsupported=0,maxVolumeCm3=peak_overlap,posts=len(posts),sweep=result,aim=marks),
        ensure_ascii=False,indent=1))

if __name__=='__main__':
    assert __debug__
    review(sys.argv[1])
