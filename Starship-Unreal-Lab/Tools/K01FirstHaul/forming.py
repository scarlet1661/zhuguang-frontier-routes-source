"""Common sheet detail from Red Falcon workshop, in centimetres."""
from press_die import *

def cutcorner(cx,cy,w,h,r):
    return rect(cx-w*.5,cy-h*.5,cx+w*.5,cy+h*.5,r)
def spun(area,lo,hi,c):
    # Bevel the metal itself, including the top rim. Material maps are not
    # responsible for the line of light that follows a flange from oblique views.
    if c==0:return prism(area,lo,hi)
    v=area.to_polygons()
    if len(v)!=1:raise ValueError('single outside contour required')
    R=np.asarray(v[0]);up=inset(area,c).to_polygons()[0]
    if len(up)!=len(R):raise ValueError('reduce chamfer '+str((len(R),len(up),c)))
    ix=np.argmin(norm(up-R[0]).ravel())
    up=np.roll(up,-ix,axis=0)
    stack=[]
    for z,w in [(lo,0),(hi-c,0),(hi-.26*c,.58),(hi,1.)]:
        stack.append([[*p,z]for p in R*(1.-w)+up*w])
    return sheet(loft('Coined',stack,['deep']*len(R),rad=0))
def quarter(d,m,T,x,y,r,z,*,tone='rail',flat=False):
    """Captive, flush quarter turn. z is the face of the parent sheet."""
    seat=disc(x,y,r,24)
    m-=d.die(T(prism(seat,z-r*.74,z+.45)),'well')
    core=disc(x,y,.67*r,20)
    d.land(T(prism(inset(seat,.08*r)-core,z-.74*r,z-.155*r)),'rim')
    bit=prism(disc(x,y,r*.63,20),z-.74*r,z-.10*r)
    bit-=prism(rect(x-.426*r,y-.097*r,x+.426*r,y+.097*r) if flat else disc(x,y,.314*r,6),z-.315*r,z+.1)
    d.land(T(bit),tone)
    return m

def paddle(d,m,T,x,y,z,w=18,h=8):
    # Two-depth finger well. The end pin and latch are inside the perimeter.
    a=cutcorner(x,y,w,h,1.6)
    m-=d.die(T(prism(a,z-3.4,z+1)),'well')
    outside=inset(a,.54)
    d.land(T(prism(outside-inset(outside,.61),z-3.4,z-.51)),'rim')
    d.land(T(prism(cutcorner(x,y+.105*h,w-3.2,h*.37,.48),z-3.4,z-.64)),'rail')
    d.land(T(prism(cutcorner(x,y-.098*h,w-4.3,h*.084,.21),z-1.45,z-.66)),'web')
    return m

