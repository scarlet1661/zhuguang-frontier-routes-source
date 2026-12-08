"""Loft both cheek pressings on a surveyed longitudinal chine; clip flat lands at the crease."""
import numpy as np
X=np.array([670,678,714,780,810,850,880,900,913,918,923,930,945,982,1022,1042,1060,1065])
Y=np.array([318.8,317.7,312.4,302.6,297.3,289.6,283.9,280.1,277.6,276.6,274.4,267.9,255.,223.1,188.7,171.5,156.,151.3])
def flank(x,z):
    base=np.interp(x,X,Y)
    return base-.32*max(-z-9.,0.)+max(z-48.,0.)*.118*max(0.,1.-abs(x-918.)/39.)
def clip(poly,axis,cut,sign):
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        h=(a[axis]-cut)*sign;k=(b[axis]-cut)*sign
        if h>=0:out.append(a)
        if (h<0<k) or (k<0<h):out.append(a+(b-a)*h/(h-k))
    return np.asarray(out)
def tiles(bound):
    pieces=[bound]
    for axis,stations in ((0,sorted({*X,*np.arange(680,1065,22)})),(1,[-20,-9,16,39,48,61,76,98,128,156])):
        for val in stations:
            split=[]
            for p in pieces:
                if p[:,axis].min()+.01<val<p[:,axis].max()-.01:
                    split.extend(q for sig in (1,-1) if len(q:=clip(p,axis,val,sig))>=3)
                else:split.append(p)
            pieces=split
    return pieces

