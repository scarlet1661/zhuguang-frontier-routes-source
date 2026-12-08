"""Low pressed shoulder and one broad planar rear fall, preserving actual rail sightlines."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh

mesh.OUT=mesh.OUT.with_name('model-r3')
# The near field between the camera and fore rail is held low. The real
# pressed return is outboard of it, towards the side wall: the cap can keep a
# substantial edge in the side view without putting a parapet before the rail.
mesh.RAILS=[0,56,90,112,153,184,225,267,315,338]
body=[23,21,20,19,17,16,-3,-4,-1,0]
grille=[0,0,0,0,0,13,-2,-3,0,0]
gun=[0,0,0,0,12,16,-3,-4,-1,0]
rail=[0,0,0,0,0,0,-15,-15,-7,0]
zero=[0]*10

def mul(v,s):
    return [n*s for n in v]

mesh.STATIONS=[
    (-1144.9,.64,zero),
    (-1020,.81,zero),
    (-1012,.815,grille),
    (-918,.815,grille),
    (-893.2,.815,zero),
    (-869.1,.815,zero),
    (-855,.815,grille),
    (-827,.815,body),
    (-600,.825,body),
    (-440,.84,body),
    (-387,.88,gun),
    (-225,.92,gun),
    (-178,.935,rail),
    (-120,.95,rail),
    (0,.99,rail),
    (320,.98,rail),
    (430,.935,rail),
    (482,.91,rail),
    (540,.86,mul(rail,.85)),
    (610,.76,mul(rail,.45)),
    (658,.72,zero),
]

SLOPE=.665
SILL_Z=364.
SILL_X=-1011.
HALFWIDTH=131.
RETURN=1.05


def plane(s,p):
    return SILL_Z+SLOPE*(p[:,0]-SILL_X)+np.maximum(0,s*p[:,1]-HALFWIDTH)*RETURN


def broad_stern(surf):
    output=mesh.Surface()
    cut=0;maxdepth=0.
    for f,slot in zip(surf.faces,surf.slots):
        p=f[:,:3]
        geom=mesh.norm(np.cross(p[1]-p[0],p[2]-p[0]))
        if p[:,0].min()>-1000 or p[:,2].max()<240 or geom[2]<.025 or slot not in (1,2):
            output.add(f,slot)
            continue
        remain=[(f,0)]
        # Split at each longitudinal bend of the cutting die. Within each
        # resulting polygon the height constraint is exactly one plane.
        left,midright=mesh.halves(f,-HALFWIDTH-f[:,1])
        if midright is None:
            bands=[(left,-1.)]
        else:
            right,mid=mesh.halves(midright,midright[:,1]-HALFWIDTH)
            bands=[(left,-1.),(mid,0.),(right,1.)]
        keep=[];changed=False
        for section,sign in bands:
            if section is None:continue
            depth=section[:,2]-plane(sign,section)
            if depth.max()<1.e-6:
                keep.append((section,slot));continue
            core,outer=mesh.halves(section,depth)
            if outer is not None:keep.append((outer,slot))
            if core is None:continue
            core=core.copy()
            target=plane(sign,core)
            maxdepth=max(maxdepth,float((core[:,2]-target).max()))
            core[:,2]=target
            core[:,3:6]=mesh.norm(np.array([-SLOPE,-sign*RETURN,1.]))
            keep.append((core,1))
            changed=True
        if changed:
            for part,s in keep:output.add(part,s)
            cut+=1
        else:output.add(f,slot)
    return output,dict(sternSlope=dict(xAnchorCm=SILL_X,zAnchorCm=SILL_Z,
              tangentDzDx=SLOPE,halfWidthCm=HALFWIDTH,returnDzDy=RETURN,
              reformedTriangles=cut,maximumSetbackCm=round(maxdepth,6)))


if __name__=='__main__':
    mesh.main(hard_faces=True,finish=broad_stern)
