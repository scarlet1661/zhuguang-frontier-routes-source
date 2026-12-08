import numpy as np
def cut(f,x):
    cross=f[(f[:,:,0].min(1)<x)&(f[:,:,0].max(1)>x)]
    pairs=[]
    for tri in cross:
        for p,q in zip(tri,np.roll(tri,1,axis=0)):
            if (p[0]-x)*(q[0]-x)<0:pairs.append(p+(q-p)*(x-p[0])/(q[0]-p[0]))
    return np.asarray(pairs)
