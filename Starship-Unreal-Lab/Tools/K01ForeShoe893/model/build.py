"""Starboard fore landing gear, on MAIN892. All section dimensions are ship centimetres."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01RailFace892.model.build import KEY,prior,find_group
from K01Boarding843.model.build import io
BASE='K01RailFace892'
FOOT='part_02218'
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
GEAR=TOOLS/'K01ShellMatch830/gear'

def face(mesh,pts,slot,out):
    p=np.asarray(pts,float)
    for i in range(1,len(p)-1):
        tri=p[[0,i,i+1]];n=prior.unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
        if n@out<0:n=-n
        dims=np.delete(np.arange(3),np.argmax(abs(n)))
        uv=tri[:,dims]/70.
        mesh.add(np.column_stack((tri,np.tile(n,(3,1)),uv,uv)),slot)

def section(z,x0,x1,y0,y1,clip,depth):
    # Wide face and two folded, receding shoulders. The inboard corners are
    # clipped independently so the narrow bottom fits around the original ram.
    rear=min(depth,(y1-y0)*.3);c=min(clip*.42,(x1-x0)*.13)
    return np.array([(x0+c,y0,z),(x1-c,y0,z),(x1,y0+rear,z),(x1,y1-depth,z),
                     (x1-clip,y1,z),(x0+clip,y1,z),(x0,y1-depth,z),(x0,y0+rear,z)])

def join(mesh,a,b,slots):
    for i in range(len(a)):
        k=(i+1)%len(a);q=np.array([a[i],a[k],b[k],b[i]])
        face(mesh,q,slots[i],q.mean(0)-(a.mean(0)+b.mean(0))*.5)

def casing(mesh):
    # Folded upper cover. Its lower opening turns back inside, leaving a
    # genuinely open mouth for the moving cheek seen from below.
    spec=[(20,350,585,296,343,35,19),(7,354,581,290,342,34,19),
          (-35,375,560,264,313,30,17),(-94,408,517,239,284,23,15),
          (-108,416,506,230,268,18,12),(-112,418,504,228,265,17,11)]
    rings=[section(*r) for r in spec]
    for a,b in zip(rings,rings[1:]):
        join(mesh,a,b,[3,3,3,5,5,5,3,3])
    face(mesh,rings[0],3,[0,0,1])
    z,x0,x1,y0,y1,c,d=spec[-1]
    mouth=section(z+1.4,x0+3,x1-3,y0+3,y1-3,c-1,d-1)
    for i in range(8):
        k=(i+1)%8
        face(mesh,[rings[-1][i],rings[-1][k],mouth[k],mouth[i]],6,[0,0,-1])
    ceiling=mouth+[0,0,10.]
    for i in range(8):
        k=(i+1)%8;q=np.array([mouth[i],mouth[k],ceiling[k],ceiling[i]])
        face(mesh,q,3,ceiling.mean(0)-q.mean(0))
    face(mesh,ceiling,3,[0,0,-1])

def shoe(mesh,top,bottom):
    # The rubber outsole and touchdown plane belong to the adjacent actor.
    levels=[(bottom,396.3,493.7,144.3,215.7,8,6),
            (bottom+1.4,394.,496.,142.,218.,8.5,6.5),
            (top-5.5,394.,496.,142.,218.,8.5,6.5),
            (top-1.7,397.2,492.8,145.2,214.8,8.5,6.5),
            (top,400.,490.,148.,212.,8.,6.)]
    rings=[section(*r) for r in levels]
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        join(mesh,a,b,[0 if j==0 else 1]*8)
    face(mesh,rings[0],0,[0,0,-1]);face(mesh,rings[-1],1,[0,0,1])

def cheek(mesh,z):
    # Folded sheet on the outboard side of the existing ram. Inside returns
    # terminate before the rod. Bottom return mounts to the upper foot cap.
    spec=[(z-.4,407,448,188,204,6,3),(z+2.4,406,449,187,206,6,3.8),
          (z+8,405,450,187,207,7,4.2),
          (-109,397,456,187,215,9,6),(-103,396,457,187,216,9,6)]
    rings=[section(*r) for r in spec]
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        join(mesh,a,b,[0,0,0,1,0,1,0,0] if i>0 else [0]*8)
    face(mesh,rings[0],0,[0,0,-1]);face(mesh,rings[-1],0,[0,0,1])

def target(f):
    return find_group(f[:,:,:3],prior.islands(f[:,:,:3]),lambda a,b:
        abs(a[0]-365)<.1 and abs(b[0]-572)<.1 and a[1]>235 and b[1]<355 and a[2]<-110)

def run():
    stock,row,uv=prior.load(BASE,KEY)
    f=np.array(stock.faces);ids=target(f);keep=np.ones(len(f),bool);keep[ids]=False
    hull=io.Surface();hull.faces=list(f[keep]);hull.slots=list(np.array(stock.slots)[keep])
    casing(hull); io.HERE=HERE; io.ORIGINS[KEY]=np.array(row['pivotCm'])
    io.ASSET=row['asset'].split('/Meshes/')[0]
    results={KEY:io.register(KEY,hull,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))}
    base=json.loads((GEAR/'manifest.json').read_bytes())['parts'][FOOT]
    path=GEAR/base['fbx'];assert hashlib.sha256(path.read_bytes()).hexdigest()==base['sha256']
    pivot=base['pivot'];raw=io.source.batch_models(path,{FOOT})[FOOT]
    z=(raw['V'][:,2]*100)+pivot[2]; foot=io.Surface();shoe(foot,z.max(),z.min());pad_faces=len(foot.faces)
    cheek(foot,z.max())
    io.ASSET=base['asset'].split('/Meshes/')[0]
    results[FOOT]=io.register(FOOT,foot,base['slotAssets'],list(raw['UV']),base['sha256'],dict(sourcePivotCm=pivot))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=results),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(removedFairing=len(ids),retainedHullTriangles=int(keep.sum()),
        newFixedFrom=int(keep.sum()),newCheekFrom=pad_faces,footBottomCm=float(z.min()),footTopCm=float(z.max())),indent=2))
if __name__=='__main__':run()
