import re
from pathlib import Path
import base64,numpy as np,json
root=Path(__file__).resolve().parents[2]
d=root/'Builds/首趟货运/Windows/WayfarerCandidate/Content/Vessels/K01'
Q=root.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-quarters-14'
def contour(positions,old):
    from collections import defaultdict
    grid=defaultdict(list)
    R=4.15
    origin=np.array([195.,145.,39.])
    for i,v in enumerate(np.floor((old[:,:3]-origin)/R).astype(int)):grid[tuple(v)].append(i)
    source=positions.copy()
    source[:,2]=47.+(positions[:,2]-48.2)*7.55/7.18
    grads=np.empty((len(source),3,3),float);stroke=np.zeros_like(source)
    for cell in set(map(tuple,np.floor((source-origin)/R).astype(int))):
        active=(np.floor((source-origin)/R)==cell).all(axis=1)
        ids=sum((grid[tuple(np.array(cell)-1+offset)] for offset in np.ndindex(3,3,3)),[])
        pts=old[ids,:3].astype(float)
        shift=old[ids,3:6].astype(float)
        delta=pts[None,:,:]-source[active,None,:]
        q=np.maximum(1.-(delta**2).sum(2)/(R*R),0.)
        weight=q**3
        mass=weight.sum(1)
        if mass.min()<1.e-8:raise ValueError(str(source[active][mass.argmin()]))
        dx=weight@shift/mass[:,None]
        stroke[active]=dx
        grads[active]=np.eye(3)+np.einsum('akj,akl->ajl',shift[None,:,:]-dx[:,None,:],delta*(6*q*q/R**2)[:,:,None])*np.array([1.,1.,7.55/7.18])/mass[:,None,None]
    return stroke,grads
def test():
    src=(Q/'quarters.inl').read_text('utf8')
    hab=json.loads((d/'interior-habitat.json').read_text('utf-8-sig'))
    old=np.frombuffer(base64.b64decode(hab['chairMotion']),'<f4',9127*21).reshape(-1,21)
    new=np.array(re.findall(r'-?\d+',src.split('Verts[]={')[1].split('};')[0]),dtype=float).reshape(-1,11)[13565:]
    v=new[:,:3]/100.
    off,G=contour(v,old)
    print('pressure',len(v),float(off[:,2].min()),np.linalg.norm(off,axis=1).max(),np.linalg.det(G).min(),(v+off)[:,2].min())
    assert np.linalg.det(G).min()>.25 and off[:,2].min() < -1.9 and np.linalg.norm(off,axis=1).max()<2.7
    raw=np.array(re.findall(r'\d+',src.split('int Faces[]={')[1].split('};')[0]),int).reshape(-1,3)
    ng=np.vstack((raw[19832:24846],raw[24846:26430]+2758,raw[26430:26714]+3689))
    def area(p):
        a,b,c=p[ng].transpose(1,0,2)
        return np.cross(b-a,c-a)
    a=area(v)
    nz=np.linalg.norm(a,axis=1)>1e-8
    assert nz.all(),(len(nz),nz.sum())
    for t in np.linspace(0,1,11):
        b=area(v+t*off)
        cos=(a*b).sum(1)/np.linalg.norm(a,axis=1)/np.linalg.norm(b,axis=1)
        assert cos.min()>0.,(cos.min(),ng[cos.argmin()])
    print('triangles and poses',len(a),11,'min cos',round(cos.min(),4))
if __name__=='__main__':test()
