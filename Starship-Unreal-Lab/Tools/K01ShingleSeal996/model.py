"""Form two rounded local fastener reliefs instead of bridging both with long tangents."""
from pathlib import Path
import sys
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleEdge996 import model as frame

def aperture():
    step=1.25
    angles=np.arange(0.,360.,step)
    rays=frame.previous.polar(angles)
    radii=np.full(len(rays),44.45)
    for base in [(-43,11),(48,-16)]:
        for t in np.linspace(-1,1,17):
            centre=base+t*np.array([1.,5.])
            projection=rays@centre
            disc=6.35**2-(centre@centre-projection**2)
            hits=(disc>=0)&(projection>0)
            radii[hits]=np.maximum(radii[hits],projection[hits]+np.sqrt(disc[hits]))
    # Ease the flanks into the circular seal only as far as each boss requires.
    guard=np.maximum.reduce([np.roll(radii,i)-.78*step*abs(i) for i in range(-18,19)])
    smooth=np.average([np.roll(guard,i) for i in range(-3,4)],axis=0,weights=[1,4,8,12,8,4,1])
    return rays*np.maximum(smooth+.22,radii+.06)[:,None]

if __name__=='__main__':
    base=frame.out
    frame.out=frame.a.pump.ev/here.name/'model'
    frame.run(base,aperture)
