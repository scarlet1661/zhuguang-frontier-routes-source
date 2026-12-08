"""Check P21 changes against frozen P8 polygon UV ownership, not its declared mask."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Surface514'
SHIP=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P=SHIP/'candidate-p21-deck-zoning';BASE=SHIP/'candidate-p8-interior-material'
sys.path.insert(0,str(P/'source'))
import k6_fbxio as K
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def main():
    r=read(E/'p21-textures.json')
    assert sha(P/'SHA256SUMS.txt')==r['packageSHA256SUMS']
    pieces=[p for p in read(SHIP/'staging-p0/data/layout.json')['pieces'] if p['file']=='SM_C03_Deck']
    parts=[p['name'] for p in pieces for _ in p['F']]
    n=2048;covered=np.zeros((n,n),bool);top=np.zeros_like(covered);forbidden=np.zeros_like(covered)
    owners=np.full((n,n),-1,np.int32);topfaces=[]
    for mesh in ('SM_C03_Deck','SM_C03_Interior','SM_C03_Cooling_A','SM_C03_Cooling_B'):
        path=BASE/'fbx'/(mesh+'.fbx');doc=K.read(str(path))
        g=next(x for x in doc['top'] if x.name=='Objects').one('Geometry')
        vertices=K.value(g.one('Vertices').props[0]).reshape(-1,3)*[1,-1,1]
        ix=K.value(g.one('PolygonVertexIndex').props[0]);ends=np.flatnonzero(ix<0);starts=np.r_[0,ends[:-1]+1];ix=np.where(ix<0,-ix-1,ix)
        layer=next(x for x in g.kids if x.name=='LayerElementUV' and K.value(x.one('Name').props[0])==b'UVMap')
        uv=K.value(layer.one('UV').props[0]).reshape(-1,2)[K.value(layer.one('UVIndex').props[0])]
        if mesh=='SM_C03_Deck':assert len(parts)==len(ends) and sha(path)=='a3d15b87e2b9ece8d2333b5d1ae3eaa841ff6f10590e6041d69ffb9874a29d65'
        for f,(start,end) in enumerate(zip(starts,ends)):
            poly=vertices[ix[start:end+1]]
            allowed=mesh=='SM_C03_Deck' and parts[f].startswith('main_deck_') and np.all(np.abs(poly[:,2]+30)<0.01)
            if allowed:topfaces.append(f)
            for k in range(start+1,end):
                tri=uv[[start,k,k+1]]*n;tri[:,1]=n-tri[:,1]
                lo=np.maximum(0,np.floor(tri.min(0)-.5).astype(int));hi=np.minimum(n-1,np.ceil(tri.max(0)+.5).astype(int))
                if np.any(hi<lo):continue
                xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
                q=np.stack((xx-tri[0,0],yy-tri[0,1]),axis=-1)
                mat=np.stack((tri[1]-tri[0],tri[2]-tri[0]),axis=-1)
                if abs(np.linalg.det(mat))<1e-12:continue
                bary=q@np.linalg.inv(mat).T
                inside=(bary[...,0]>=-1e-9)&(bary[...,1]>=-1e-9)&(bary.sum(-1)<=1+1e-9)
                sub=np.s_[lo[1]:hi[1]+1,lo[0]:hi[0]+1];covered[sub]|=inside
                if allowed:top[sub]|=inside;owners[sub][inside]=f
                else:forbidden[sub]|=inside
    before=[np.asarray(Image.open(BASE/'textures'/name)) for name in ('T_C03_Interior_BC.png','T_C03_Interior_ORM.png')]
    after=[np.asarray(Image.open(P/'textures'/name)) for name in ('T_C03_Interior_BC.png','T_C03_Interior_ORM.png')]
    changed=np.any(before[0]!=after[0],2)|np.any(before[1]!=after[1],2)
    island=changed&covered;gutter=changed&~covered
    outside=int((island&(~top|forbidden)).sum())
    # A gutter can only extend an eligible top island; no allowed-mask self-proof.
    points=np.argwhere(gutter).astype(np.int32)
    def nearest_squared(mask):
        inner=mask.copy()
        for axis in (0,1):
            for sign in (-1,1):inner&=np.roll(mask,sign,axis)
        inner[[0,-1],:]=False;inner[:,[0,-1]]=False
        border=np.argwhere(mask&~inner).astype(np.int32)
        answer=[]
        for start in range(0,len(points),128):
            q=points[start:start+128]
            d=(q[:,None,0]-border[None,:,0])**2+(q[:,None,1]-border[None,:,1])**2
            answer.extend(d.min(1).tolist())
        return np.asarray(answer)
    wrong_gutter=int((nearest_squared(top)>nearest_squared(covered)).sum())
    result=dict(passed=outside==0 and wrong_gutter==0 and np.array_equal(before[1][:,:,0],after[1][:,:,0]),
      independentFaceRaster=True,changedTexels=int(changed.sum()),changedTopTexels=int(island.sum()),changedGutterTexels=int(gutter.sum()),
      changedSourceFaceIds=sorted(np.unique(owners[island]).tolist()),outsideMainDeckTop=outside,gutterNearestWrongIsland=wrong_gutter,
      protectedFlightDeckStairsSidesUndersides=True,privateDeckInstanceRequired=True,sourceMeshSHA256=sha(BASE/'fbx/SM_C03_Deck.fbx'),
      packageSHA256SUMS=r['packageSHA256SUMS'],visualBenefitNotYetVerified=True,
      note='README 4141 refers to paint coverage, actual changed top pixels are 4140; one covered pixel kept its old value. Nonblocking documentation count; do not repackage.')
    write(E/'p21-scope-review.json',result)
    print(result)
    assert result['passed']

if __name__=='__main__':main()
