"""Use the fixed K-01 outer aperture, not the pre-fairing wall, as the coaming datum.
Ship cm are X bow, Y boarding side, Z up. This is a derivative of H24,
never the entire ship. The passenger doors, runners and pressure seats stay native.
"""
import json, hashlib, struct
import numpy as np
from pathlib import Path
from kiln import HERE,OUT,load,digest,issue
import lookout as gl
from shipwright import package, PARTS, surfaces

ZONE='H08R3DHab14F18K19B22C21C22DEF23E24B25AB47CD48B3R50A52A53B54A55B57A58A62F64B65A66A67B68A69A69B70C71A72A73D74B79B78A81A83A84B85A86A'
HAB=OUT.parent/'K01Interior1032'/ZONE
FILE=HAB/'K01-helm.glb'
SHA='5bbd47e77ea5f99bbd341483d3723279a29db7e7908b3839b6c294781f69ef53'
KEY='SM_BoardingFrame81_125a4fe'
SLOT='M_mat_0232_3f6ea76'
ASSET='SM_AirlockPocket'
class Cabin:
    def __init__(self):
        self.raw=FILE.read_bytes()
        assert hashlib.sha256(self.raw).hexdigest()==SHA
        size=struct.unpack_from('<I',self.raw,12)[0]
        self.top=json.loads(self.raw[20:20+size])
        self.start=28+size
    def read(self,k):
        e=self.top['accessors'][k];v=self.top['bufferViews'][e['bufferView']]
        assert not v.get('byteStride')
        n={'VEC3':3,'VEC2':2,'SCALAR':1}[e['type']]
        return np.frombuffer(self.raw,dtype={5125:'<u4',5126:'<f4',5123:'<u2'}[e['componentType']],
                 count=n*e['count'],offset=self.start+v.get('byteOffset',0)+e.get('byteOffset',0)).reshape(-1,n)
    def get(self,name):
        mesh=next(v['mesh'] for v in self.top['nodes'] if v['name']==name)
        for p in self.top['meshes'][mesh]['primitives']:
            at=p['attributes']
            yield (np.hstack([self.read(at[k]) for k in ['POSITION','NORMAL','TEXCOORD_0']]),
                   self.read(p['indices']).reshape(-1,3),self.top['materials'][p['material']]['name'])
def seal_edge(cloud,sign):
    s=cloud[(cloud[:,9]==17)&(cloud[:,10]==2),:9].reshape(-1,3,3)
    s=s[(s[:,:,1].min(1)>315)&(np.max(np.abs(s[:,:,0]),axis=1)<121)]
    v,i=np.unique(s.reshape(-1,3),axis=0,return_inverse=True);i=i.reshape(-1,3)
    from collections import Counter,defaultdict
    c=Counter(tuple(sorted((int(x),int(y))))for x,y in zip(i.flatten(),np.roll(i,-1,axis=1).flatten()))
    link=defaultdict(list)
    for (x,y),n in c.items():
        if n==1:link[x].append(y);link[y].append(x)
    last=None;node=int(np.argmin(np.linalg.norm(v-[0.,350.477,257.],axis=1)))
    out=[v[node]]
    while True:
        adj=[i for i in link[node] if i!=last and v[i,0]*sign>=-.01]
        if len(adj)!=1:break
        last,node=node,adj[0];out.append(v[node])
        if out[-1][2]<-9:break
    out=np.array(out,dtype=float)
    assert 15<=len(out)<=19 and out[-1,2]==-11. and np.all(np.diff(out[:,2])<.01) and np.all(out[:,1]>350)
    return out

def aperture(A):
    left=seal_edge(A,-1);right=seal_edge(A,1)
    return np.vstack([left[:0:-1],right])
def formed(edge):
    # Flat bearing lands on both 349.0 cm shoulders. Grow the rolled inner edge
    # from each actual rubber vertex. Keep the +/-90 cm sliding throat clear.
    X,Y,Z=edge.T
    normal=np.column_stack((np.sign(X)*np.clip((abs(X)-92.2)/19.8,0,1), np.clip((Z-235)/22,0,1)))
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    # Return onto the fixed jamb, not the movable blanks. At the crown the
    # final leg laps under the existing header, meeting its 267.50 cm inside edge.
    top=np.clip((Z-239.)/18.,0,1)
    height=Z+top*10.54
    height[np.abs(X)>92]=np.minimum(height[np.abs(X)>92],267.5)
    wall=349.+.22*top
    rings=[]
    def fold(dist,inset):
        p=edge.copy()
        p[:,[0,2]]-=normal*inset
        p[:,1]-=dist
        rings.append(p)
    fold(0,0);fold(.08,.19);fold(.23,.31);fold(.43,.35)
    rings.append(np.stack((X-.35*normal[:,0],wall+.08,Z-.35*normal[:,1]),axis=1))
    rings.append(np.stack((X,wall,Z),axis=1))
    # The head folds up under the upper gasket. Turn the flanks into the
    # rear lands with no zero-width triangles near the end of the curve.
    take=np.flatnonzero(top>0.)
    left,right=take[0]-1,take[-1]+1
    back=np.column_stack((np.clip(X,-111.36,111.36),wall+.027,height))
    # The small amount of stock exposed by the bend on the angled shoulder
    # must bridge between the head and the 349 cm vertical seat.
    ss=[0.]
    for a,b in zip(edge,edge[1:]):ss.append(ss[-1]+np.linalg.norm(a-b))
    verts=[]
    def strip(a,b,i):
        A,B,C,D=a[i],a[i+1],b[i+1],b[i]
        pts=np.array([A,B,C,D])[:,[0,2,1]]
        # Outwards is toward the centre of the opening and the boarding side.
        out=np.array([-normal[i,0],-normal[i,1],0.])
        if a is rings[-1]:out=np.array([0.,0.,1.])
        coords=np.column_stack((np.array([ss[i],ss[i+1],ss[i+1],ss[i]]),
               [A[1]+A[2],B[1]+B[2],C[1]+C[2],D[1]+D[2]]))*.01
        for idx in [[0,1,2],[0,2,3]]:
            P,Q,R=pts[idx]
            N=np.cross(Q-P,R-P);L=np.linalg.norm(N)
            assert L>1.e-5,(i,P,Q,R)
            N/=L
            if np.dot(N,out)<0:idx=idx[::-1];N=-N
            for k in idx:verts.append([*list(pts[k]*.01),*N,*coords[k]])
    for a,b in zip(rings,rings[1:]):
        for i in range(len(edge)-1):strip(a,b,i)
    for i in range(left,right):strip(rings[-1],back,i)
    return np.array(verts,dtype='<f4')
def pocket():
    (V,F,slot),=Cabin().get(KEY)
    assert slot==SLOT and F.shape==(1433,3)
    cm=V[F][:,:,[0,2,1]]*100.
    assert np.allclose(cm[-9:].max((0,1)),[112,417,273.0689],atol=.001)
    spare=F[:1424]
    assert np.max(cm[:-9,:,1])<=349.001
    cloud,names=surfaces()
    assert names[17]=='K01_WindowSeal'
    edge=aperture(cloud);new=formed(edge)
    assert new[:,2].min()*100>348.99 and new[:,2].max()*100<352.04
    idx,back=np.unique(spare.reshape(-1),return_inverse=True)
    finish=np.vstack([V[idx],new])
    faces=np.hstack([back.ravel(),len(idx)+np.arange(len(new))]).astype(np.uint32)
    assert np.array_equal(finish[faces[:1424*3]],V[spare.ravel()])
    # Test reconstructed seam in GLB quantization and the full door sweep.
    trim=new[:,[0,2,1]]*100.
    error=np.max(np.min(np.linalg.norm(edge[:,None]-trim[None,:],axis=-1),axis=1))
    travel=load(HAB/'changes.json')['door79']['travelClearance']
    assert travel['fullStrokeCm']==95 and travel['boundsCm'][1][1]==347.65
    clearance=float(np.min(trim[:,1]))-travel['boundsCm'][1][1]
    assert error<.0001 and clearance>1.34
    assert np.max(abs(trim[:,0]))<=112.001
    assert trim[(abs(trim[:,0])<=90),2].min()>=256.63
    # Evaluate the old outboard face against the straight part of each side at eye/sill height.
    def offset(sign):
        side=edge[(edge[:,0]*sign>111.98)&(edge[:,2]>0)]
        side=side[side[:,2].argsort()]
        height=np.interp(130.,side[:,2],side[:,1])
        assert 350.<height<352. and np.ptp(side[:,2])>200.
        return round(float(np.max(cm[-9:,:,1][cm[-9:,:,0]*sign>111.99])-height),3)
    stats=dict(signedTriangles=1424,retiredTriangles=9,lip=len(new)//3,seamNodes=len(edge),
          measuredEndsCm=cm[[1425,1430],:,1].max(1).tolist(),oldOverrunAt130Cm=[offset(-1),offset(1)],
          maxSeamErrorCm=float(error),fullSweepClearanceCm=clearance,
          travelCm=travel['fullStrokeCm'],native=KEY,source=SHA)
    return finish,faces,stats
def packet():
    V,F,stats=pocket()
    glb=gl.File([dict(name=SLOT,pbrMetallicRoughness=dict(baseColorFactor=[.32,.33,.31,1.],metallicFactor=.05,roughnessFactor=.62))])
    glb.attach(ASSET,mesh=glb.mesh(ASSET,[(0,V,F)]))
    pts=V[:,[0,2,1]]*100.
    plan={ASSET:dict(triangles=len(F)//3,bounds=[pts.min(0).tolist(),pts.max(0).tolist()],materials=[SLOT])}
    return glb.bytes(),plan,stats
def identity():
    return {**{p:digest(HERE/p) for p in ('coaming.py','locks_import.py','kiln.py','shipwright.py','lookout.py')},
        'frame':digest(FILE),'airlock':digest(HAB/'changes.json'),'shell':package(PARTS[1])[1]['sha256']}
def mark_for(sha):
    # A different projection pass can depend on the same pressure mesh. Each
    # set of cook inputs owns its own receipt, even with identical vertices.
    return 'pocket-'+sha[:12]+'-'+hashlib.sha256(gl.js(identity()).encode('utf8')).hexdigest()[:12]

def cook():
    data,plan,stats=packet()
    sha=hashlib.sha256(data).hexdigest()
    def setup(host):
        (host/'wharf.glb').write_bytes(data)
        (host/'wharf.json').write_text(gl.js(plan),'utf8')
        task=host/'portlight.py'
        s=(HERE/'locks_import.py').read_text('utf-8')
        assert s.count('/Game/FirstHaulLocks')==1
        task.write_text(s.replace('/Game/FirstHaulLocks','/Game/FirstHaulDoorway'),'utf8')
        return task
    mark=mark_for(sha)
    issue(mark,978,'FirstHaulDoorway','FIRST_HAUL_LOCKS',identity,setup,(ASSET,),dict(assets=plan,glb=sha,interfaces=stats))
    receipt=load(OUT/mark/'receipt.json')
    assert receipt['inputs']==identity() and receipt['glb']==sha and receipt['assets']==plan
    gl.write(OUT/'pocket-formed.json',gl.js(dict(key=mark,glb=sha,assets=plan)))
    print(mark,stats)
if __name__=='__main__':
    import sys
    if '--cook' in sys.argv:cook()
    else:print(packet()[1:])
