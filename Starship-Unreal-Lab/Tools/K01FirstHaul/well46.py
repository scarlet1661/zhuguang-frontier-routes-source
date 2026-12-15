"""ZG-K01-FIRSTHAUL-WELL-46 · liner of the port roof-ladder well (K-01).

    from well46 import well46
    skins = well46()            # list[Skin], fixed parts, ship cm

Ship centimetres, X forward, Y starboard, Z up. Nothing here moves and no
existing part is changed.

What the well really is (measured, see README)
  The back wall is the flat face of SM_K01_FlushBay at y -340.0, x 325..405,
  z 91..254, material Shadow (black). The stowed ladder stands 1.2 to 1.7 cm
  off it: side rails at y -341.5/-341.7, the three rung rows of the first
  flight at -341.2 (z 132, 160, 188). The bay has its own bosses on the wall,
  1.15 cm proud: four rod seats (6 x 4 cm) and four pin seats (radius 3). Between the rails and between the rung rows the well
  is empty out to the cover. So only a thin liner fits behind the ladder, and
  anything with height has to stand in the windows between the rungs.

Parts
  WellLinerSheet   toolSteel  0.5 cm sheet on the back wall with a 0.9 cm
                              edge fold. Cut clear round the four rod seats
                              and the four pin seats (toolCast edge frames).
  WellLinerBeads   toolSteel  three pressed beads, 2.1 cm proud, in the
                              windows between the rung rows: they stiffen the
                              sheet and give the wall something to catch light.
  WellLinerGuides  toolSteel  two upright folded guides outside the rails,
                              4.5 cm proud, leading the ladder back in.
  WellBuffers      toolGrip   rubber seats behind each stowed rung row and
                              behind both rails, 0.2 cm short of the ladder.
"""
import os,sys
from pathlib import Path
try:
    import forming
except ImportError:
    for _p in [os.environ.get('K01_TOOLS')]+[str(p/'Starship-Unreal-Lab/Tools/K01FirstHaul') for p in Path(__file__).resolve().parents]:
        if _p and (Path(_p)/'forming.py').exists():sys.path.insert(0,_p);break
    else:raise RuntimeError('set K01_TOOLS to Starship-Unreal-Lab/Tools/K01FirstHaul')
from forming import *

WALL=-340.              # back wall of SM_K01_FlushBay
SEAT=.02                # the sheet stands this far off the wall
SHEET=.5
CL=365.                 # ladder centre line
AREA=(326.3,92.2,403.7,252.8)
ROD_SEATS=[(331.2,103.,339.3,111.),(331.2,192.,339.3,200.)]      # near side; mirrored about CL
PIN_SEATS=[(339.,220.),(339.,247.)]
RUNG_ROWS=(132.,160.,188.)
BEADS=(120.,147.,175.)

# local x = ship x, local y = ship z, local z = outboard from the wall
U=align([0,WALL-SEAT,0],[1,0,0],[0,0,1],[0,-1,0])
def both(shape):return shape+shape.mirror([1,0]).translate([2*CL,0])

def cutouts():
    c=None
    for a in ROD_SEATS:
        r=rect(*a,1.5);c=r if c is None else c+r
    for x,z in PIN_SEATS:c=c+disc(x,z,3.7,24)      # the bay's own pin bosses are 3 cm in radius
    return both(c)

def sheet_skin():
    d=D('WellLinerSheet')
    area=rect(*AREA,2.);holes=cutouts()
    d.land(U(prism(area-holes,0,SHEET)),'toolSteel')
    # edge fold: the sheet is a shallow tray, not a decal on the wall
    d.land(U(spun(area,SHEET,SHEET+.9,.35)-prism(inset(area,1.3),0,3)),'toolSteel')
    # cast edge frames round the cut-outs keep the sheet edge off the seats
    d.land(U(prism((holes.offset(.9,mf.JoinType.Round)-holes)^inset(area,1.3),SHEET,SHEET+.22)),'toolCast')
    return d.result()

def bead_skin():
    d=D('WellLinerBeads')
    for z in BEADS:
        d.land(U(spun(rect(342.,z-4.,388.,z+4.,3.),SHEET,SHEET+2.1,1.5)),'toolSteel')
    return d.result()

def guide_skin():
    d=D('WellLinerGuides')
    g=rect(327.9,100.,329.9,190.,.4)
    for s in (g,g.mirror([1,0]).translate([2*CL,0])):
        d.land(U(spun(s,SHEET,SHEET+4.5,.35)),'toolSteel')
    return d.result()

def buffer_skin():
    d=D('WellBuffers')
    for z in RUNG_ROWS:
        for x in (352.,378.):
            d.land(U(spun(rect(x-7.,z-1.6,x+7.,z+1.6,.8),SHEET,SHEET+.48,.2)),'toolGrip')
    for z in (124.,152.,180.):
        d.land(U(prism(both(rect(331.6,z-4.,336.4,z+4.,1.)),SHEET,SHEET+.73)),'toolGrip')
    return d.result()

def well46():
    return [sheet_skin(),bead_skin(),guide_skin(),buffer_skin()]

if __name__=='__main__':
    for s in well46():print(s.name,len(s.idx),s.slots,s.p.min(0).round(2),s.p.max(0).round(2))
