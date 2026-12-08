"""Seat the near removable cover onto the adjacent shoulder skin in the selected MAIN867 shape."""
from pathlib import Path
import json,sys
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding843.model import build as boarding
io=boarding.io
BASE=TOOLS/'K01HullArcs867/model'
KEY='part_02488'
EVIDENCE=TOOLS.parent/'Automation/Evidence'/HERE.parent.name

def islands(xyz):
    vertices,inverse=np.unique(np.round(xyz.reshape(-1,3),3),axis=0,return_inverse=True)
    parent=list(range(len(vertices)))
    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    for a,b,c in inverse.reshape(-1,3):
        a,b,c=root(a),root(b),root(c)
        parent[b]=parent[c]=a
    return np.array([root(k) for k in inverse.reshape(-1,3)[:,0]])

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def lower(p):
    x,y,z=p.T
    inner=316.+8*np.clip((x+840)/420,0,1)
    outside=656.-(x+873.)*271./721.
    q=np.clip((y-inner)/(outside-inner),0.,1.)
    front=smooth((x+815.)/270.)
    datum=345.8+5.0*front-(77.-1.3*front)*q**(1.7-.36*front)
    datum+=18.*q*smooth((x+735.)/285.)
    # Round the takeoff from the stock support plane. Below it both sides
    # of the existing mounting return retain their exact coordinates.
    h=np.maximum(z-datum,0.)
    # Carry the grading over the length of the cover; the grille end sits
    # higher on its real ledge without acquiring a separate hump.
    press=.83-.17*smooth((x+705.)/270.)
    return press*smooth((y-inner)/52.)*np.where(h<12.,h*h/24.,h-6.)

def edit(faces):
    result=faces.copy()
    p=result[:,:,:3].reshape(-1,3).copy()
    drop=lower(p)
    result[:,:,2]-=drop.reshape(-1,3)
    grad=np.column_stack([(lower(p+d)-lower(p-d))/.04 for d in np.eye(3)*.02])
    # Transform the authored split normals with the inverse transpose of
    # the local bend; this preserves both the rolled edge and the flat feet.
    n=faces[:,:,3:6].reshape(-1,3).copy()
    n[:,2]/=1.-grad[:,2]
    n[:,:2]+=n[:,2,None]*grad[:,:2]
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-12)
    result[:,:,3:6]=n.reshape(-1,3,3)
    return result,drop

def split(face):
    # Equal edge criteria on both incident triangles keep the rolled sheet
    # closed, including the shared position edges at a material boundary.
    a0=face[:,:3]
    a1=np.roll(a0,-1,axis=0)
    lengths=np.linalg.norm(a1-a0,axis=1)
    # Flat mounting returns and straight runs need no extra tessellation.
    if max(lengths)<=18.:
        yield face
        return
    error=np.abs(lower((a0+a1)/2)-(lower(a0)+lower(a1))/2)
    rolled_end=(np.maximum(a0[:,0],a1[:,0])>-525.)|(np.minimum(a0[:,0],a1[:,0])<-798.)
    edges=(lengths>56.)|((lengths>22.)&(error>.23))|((lengths>18.)&rolled_end)
    if not np.any(edges):
        yield face
        return
    if np.all(edges):
        a,b,c=face
        ab,bc,ca=(a+b)/2,(b+c)/2,(c+a)/2
        pieces=((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca))
    else:
        i=next(i for i in range(3) if edges[i] and (sum(edges)==1 or edges[(i+1)%3]))
        a,b,c=np.roll(face,-i,axis=0)
        ab=(a+b)/2
        pieces=((a,ab,c),(ab,b,c)) if sum(edges)==1 else ((a,ab,c),(ab,b,(b+c)/2),(ab,(b+c)/2,c))
    for piece in pieces:
        yield from split(np.asarray(piece))

def main():
    row=json.loads((BASE/'manifest.json').read_bytes())['parts'][KEY]
    mesh,row,uv,_=boarding.load_mesh(BASE,KEY,np.array(row['pivotCm']))
    xyz=np.asarray(mesh.faces)[:,:,:3]
    owner=islands(xyz)
    slot=np.array(list(row['slotAssets']))[mesh.slots]
    i=np.isin(owner,np.unique(owner[(slot=='K01_Sage')&(xyz[:,:,2].max(1)>330)]))
    assert len(np.unique(owner[i]))==1 and i.sum()==1905
    original=np.asarray(mesh.faces)
    selected=[];selected_slots=[]
    for f,s in zip(original[i],np.asarray(mesh.slots)[i]):
        for t in split(f):
            selected.append(t);selected_slots.append(s)
    selected=np.asarray(selected)
    revised,drop=edit(selected)
    assert np.array_equal(revised[:,:,6:],selected[:,:,6:])
    def crossed(f):
        return np.cross(f[:,1,:3]-f[:,0,:3],f[:,2,:3]-f[:,0,:3])
    oldn,newn=crossed(selected),crossed(revised)
    turns=np.sum(oldn*newn,axis=1)
    bad=np.flatnonzero((np.linalg.norm(oldn,axis=1)>.001)&(turns<=0))
    assert not len(bad),('reversed cover faces',bad.tolist())
    mesh.faces=list(original[~i])+list(revised)
    mesh.slots=list(np.asarray(mesh.slots)[~i])+selected_slots
    io.HERE=HERE;io.ASSET=row['asset'].split('/Meshes/')[0]
    io.ORIGINS[KEY]=np.array(row['pivotCm'])
    row=io.register(KEY,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:row}),indent=2))
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    audit=dict(source='K01HullArcs867',part=KEY,coverTrianglesBefore=int(i.sum()),coverTrianglesAfter=len(revised),untouchedOtherTriangles=int((~i).sum()),
               peakDropCm=round(float(drop.max()),2),upperCoverInversions=0)
    (EVIDENCE/'shape-check.json').write_text(json.dumps(audit,indent=2))
    print(audit)
if __name__=='__main__':main()
