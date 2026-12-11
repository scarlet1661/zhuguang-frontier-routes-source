"""Isolated seat. Match glTF wedges to exact author vertices and keep the original chair finish."""
import base64,hashlib,json,struct
from pathlib import Path
import numpy as np

def motion(folder):
    def read(p):return json.loads(p.read_bytes())
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    lab=Path(__file__).resolve().parents[2]
    src=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h22-seat-load'
    rig=src/'loads/seat-cushion.npz'
    manifest=src/'SHA256SUMS.txt'
    assert sha(manifest)==read(folder/'changes.json')['seatLibraries']['load']['manifest']=='ebc78e90af46eb85565848e038858dd22eae3eb9b2fa8bef038bd0c4b2d8bf0f'
    assert [line.split()[0] for line in manifest.read_text().splitlines() if line.endswith('loads/seat-cushion.npz')]==[sha(rig)]
    b=(folder/'K01-helm.glb').read_bytes()
    assert hashlib.sha256(b).hexdigest()==read(folder/'cooked.json')['glb']
    length=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+length])
    def data(i,t='<f4'):
        row=doc['accessors'][i]
        view=doc['bufferViews'][row['bufferView']]
        return np.frombuffer(b,t,count=view['byteLength']//4,offset=28+length+view['byteOffset']).reshape(row['count'],-1)
    mesh,=[m for m in doc['meshes'] if m['name'].startswith('SM_DiningFactory3_')]
    section,=mesh['primitives']
    def attr(key):return data(section['attributes'][key])
    v=attr('POSITION')[:,[0,2,1]]
    n=attr('NORMAL')[:,[0,2,1]].astype(float)
    uv=attr('TEXCOORD_0').astype(float)
    indices=data(section['indices'],'<u4').reshape(-1,3)
    with np.load(rig,allow_pickle=False) as archive:
        rest=archive['position']
        loaded=archive['loaded']
    index={tuple(row):j for j,row in enumerate(rest.astype('f4')*np.float32(.01))}
    wedge=np.array([index[tuple(row)] for row in v])
    assert len(index)==len(set(wedge))==8315 and len(indices)==16626 and len(v)==9127
    a,b,c=indices.T
    # Preserve authored corner normals. Rotate them by the change of the one-ring surface.
    def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-14)
    def field(x):
        p=x[wedge]
        ab=p[b]-p[a]; ac=p[c]-p[a]
        face=np.cross(ac,ab)
        normal=np.zeros_like(x)
        for j in (a,b,c):np.add.at(normal,wedge[j],face)
        return unit(normal)[wedge]
    u=field(rest);w=field(loaded)
    assert (u*w).sum(1).min()>.75
    axis=np.cross(u,w)
    target=unit(n+np.cross(axis,n)+np.cross(axis,np.cross(axis,n))/(1+(u*w).sum(1,keepdims=True)))
    def basis(pos,norm):
        p=pos[wedge]
        ab=p[b]-p[a];ac=p[c]-p[a]
        x,y=uv[b]-uv[a],uv[c]-uv[a]
        d=x[:,0]*y[:,1]-x[:,1]*y[:,0]
        t=(ab*y[:,1,None]-ac*x[:,1,None])*np.sign(d)[:,None]
        v=(ac*x[:,0,None]-ab*y[:,0,None])*np.sign(d)[:,None]
        tang=np.zeros_like(n);bit=np.zeros_like(n)
        for j in (a,b,c):
            np.add.at(tang,j,unit(t))
            np.add.at(bit,j,unit(v))
        tang-=norm*(tang*norm).sum(1,keepdims=True)
        bad=np.linalg.norm(tang,axis=1)<1.e-7
        tang[bad]=np.cross(norm[bad],np.eye(3)[np.argmin(abs(norm[bad]),axis=1)])
        tang=unit(tang)
        flip=(np.cross(norm,tang)*bit).sum(1)<0
        return tang,flip
    t,sign=basis(rest,n)
    end,_=basis(loaded,target)
    a=np.column_stack((rest[wedge],(loaded-rest)[wedge],n,target,uv,t,end,sign)).astype('<f4')
    assert np.isfinite(a).all() and a.shape==(9127,21) and -2.54<a[:,5].min()<-2.53
    payload=a.tobytes()+indices.astype('<i4').tobytes()
    return base64.b64encode(payload).decode('ascii')
