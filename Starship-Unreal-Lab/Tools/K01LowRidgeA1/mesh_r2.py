"""A1 R2: continuous broad shoulder facets around local equipment seats."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh

mesh.OUT=mesh.OUT.with_name('model-r2')
# A shallow crown, a wide primary sheet, one downturned shoulder bevel and a
# seated toe. The protected equipment occupies the middle of each local seat.
mesh.RAILS=[0,55,90,113,155,171,212,240]
cap=[29,27,25,24,21,20,0,0]
grille=[0,0,0,0,21,20,0,0]
gun=[0,0,0,17,21,20,0,0]
rail=[0,0,22,23,21,20,0,0]
zero=[0]*8

def scaled(h,s):
    return [round(v*s,4) for v in h]

mesh.STATIONS=[
    (-1144.9,.73,zero),
    (-1129,.79,scaled(cap,.52)),
    (-1094,.93,scaled(cap,.90)),
    (-1042,1.,cap),
    (-1012.5,1.,grille),
    (-921.0,1.,grille),
    # Protect the short existing transverse crimp at the right side of the
    # radiator apron. The other 125 cm of that assembly retains both facets.
    (-893.2,1.,zero),
    (-869.1,1.,zero),
    (-855.0,1.,grille),
    (-829.0,1.015,cap),
    (-625,1.10,cap),
    (-440,1.13,cap),
    (-387,1.12,gun),
    (-213,1.12,gun),
    (-165,1.11,cap),
    (-111,1.10,rail),
    (410,1.04,rail),
    (460,1.,scaled(cap,.91)),
    (520,.98,scaled(cap,.78)),
    (580,.91,scaled(cap,.48)),
    (625,.85,scaled(cap,.18)),
    (658,.78,zero),
]

if __name__=='__main__':
    mesh.main(hard_faces=True)
