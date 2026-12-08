"""Full-depth paired carrier cheeks with bored eyes, radiused rims and a relieved underside."""
import json
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForePlate909 import plate
from K01ForeFootYoke903 import check
from K01Carrier911.model import clip

base=plate.prior.base
OUT=plate.OUT.parent/HERE.name
CHEEKS=(170.55,215.)
LENGTH=55.
WIDTH=5.05


def outline(inset):
    # Two concentric ends and mildly cambered rails all the way between them.
    r=5.15-inset
    semicircle=lambda x,angles:[(x+r*np.cos(a),r*np.sin(a)) for a in angles]
    top=[(7,5.22-inset),(16,5.48-inset),(27.5,5.62-inset),(39,5.48-inset),(48,5.22-inset)]
    return (semicircle(0,np.linspace(np.pi/2,1.5*np.pi,25))
            +[(x,-z) for x,z in top]
            +semicircle(LENGTH,np.linspace(-np.pi/2,np.pi/2,25))+top[::-1])


def cast_cheek(cy):
    g=base.Piece()
    rim=.30
    holes=[(0,2.80),(LENGTH,3.12)]
    def contours(inset):
        return [outline(inset)]+[base.circle(x,0,r+inset,48) for x,r in holes]
    face=base.Piece()
    loops=contours(rim)
    base.plate(face,loops[0],loops[1:],cy,WIDTH,2)
    for tri in face.tris:
        if np.ptp(np.asarray(tri)[:,1]) < .001:
            g.poly(tri,2)
    rings=[]
    for y,inset in [(-WIDTH/2,rim),(-WIDTH/2+.09,.09),(-WIDTH/2+rim,0),
                    (WIDTH/2-rim,0),(WIDTH/2-.09,.09),(WIDTH/2,rim)]:
        rings.append([[(x,cy+y,z) for x,z in p] for p in contours(inset)])
    for first,second in zip(rings,rings[1:]):
        for i,(a,b) in enumerate(zip(first,second)):
            base.old.band(g,b,a,2) if i==0 else base.old.band(g,a,b,2)
    out=base.Piece()
    for t in g.tris:
        polygons=[list(np.array(t))]
        for z in (-5.,-1.):
            split=[]
            for poly in polygons:
                if min(p[2] for p in poly)<z<max(p[2] for p in poly):
                    split.extend((clip(poly,2,z,1),clip(poly,2,z,-1)))
                else:
                    split.append(poly)
            polygons=split
        for poly in polygons:
            points=np.array(poly)
            u=(points[:,1]-cy+WIDTH/2)/WIDTH
            relief=np.clip((-1.-points[:,2])/4.,0.,1.)
            # The sole folds past opposite flanks of the two arms.
            offset=(-.85 + 1.70*(1.-u)*relief if cy==CHEEKS[0]
                    else -.65 + (.65+.85*(1.-2*u))*relief)
            points[:,1]+=offset
            out.poly(points,2)
    return out


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    author=np.load(plate.prior.OUT/'author.npz')
    all_parts={k:(author[k],author[k+'_slots']) for k in author.files if not k.endswith('_slots')}
    shoe=np.load(OUT.parent/'K01AnkleSeat910/plate.npz')
    all_parts['Shoe']=shoe['Shoe'],shoe['Shoe_slots']
    carrier=base.Piece()
    for cy in CHEEKS:
        arm=cast_cheek(cy)
        carrier.tris.extend(arm.tris);carrier.mat.extend(arm.mat)
    for a,b in [(166.85,178.1),(205.5,217.35)]:
        base.pin(carrier,55,0,a,b,2.88)
    mount=base.Piece()
    # The inboard ceiling lug sits outside the new full-width carrier eye.
    for cy in (165.45,220.45):base.roof(mount,548,cy,-46.6,2.5,2.7)
    for a,b in [(163.83,172.65),(211.45,221.94)]:base.pin(mount,548,-46.6,a,b,2.50)
    for cy in (141.7,161.9):base.roof(mount,586,cy,-46.6,2.5,2.55)
    for a,b in [(140.25,146.3),(157.,163.32)]:base.pin(mount,586,-46.6,a,b,2.35)
    saved={}
    for name,g in [('Carrier',carrier),('Mount',mount)]:
        ts=np.array(g.tris);ms=np.array(g.mat)
        area=np.linalg.norm(np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]),axis=1)
        ts,ms=ts[area>1e-6],ms[area>1e-6]
        all_parts[name]=ts,ms
        saved[name]=ts;saved[name+'_slots']=ms
    check.main(lambda:all_parts,plate.motion,OUT)
    np.savez_compressed(OUT/'carrier.npz',**saved)

if __name__=='__main__':build()

