"""D2 r1. Manufacture the cheek from four ruled lands, seated on the native end frame."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build as stock


class PlanarEndframe(stock.Endframe):
    # Parameter-space breaks correspond to the four sustained MAIN828 facets,
    # regardless of the radial angle of their tips at the engine end.
    landmarks=np.array([stock.LOW,-5.8,14.6,46.5,stock.HIGH])
    half_bevel=.38

    def __init__(self,data,pivot,side):
        super().__init__(data,pivot,side)
        self.extra_angles=[float(a+d) for a in self.landmarks[1:-1] for d in (-.42,-.20,0.,.20,.42)]
        directions=[]
        distances=[]
        for lo,hi in [(-29,-11),(-3,11),(20,42),(53,70)]:
            angles=np.linspace(lo,hi,40)
            rho=self.old_radius(np.full(40,-1040.),angles)
            points=np.array([np.sin(np.radians(angles)),np.cos(np.radians(angles))]).T*rho[:,None]
            center=points.mean(axis=0)
            _,_,axes=np.linalg.svd(points-center,full_matrices=False)
            normal=axes[-1]
            if normal@center<0:normal=-normal
            directions.append(normal)
            distances.append(normal@center)
        self.planes=np.array(directions)
        self.rear_d=np.array(distances)
        self.front_d=np.array([193.,189.8,183.0,169.4])
        self.inverse=np.array([np.linalg.inv(self.planes[i:i+2]) for i in range(3)])

    def bounds(self,angle):
        a=np.asarray(angle)
        return np.full_like(a,-1114.,dtype=float), np.full_like(a,-1039.,dtype=float)

    def yz(self,f,a):
        f,a=np.broadcast_arrays(np.asarray(f),np.asarray(a))
        progress=f*75/55.
        # Straight runs, with a tangent fillet only where the wedge meets its
        # heel; it stays tangent to the installed facet for the last 15 cm.
        interp=np.where(progress<=.90,progress,np.where(progress>=1.10,1.,1.-(1.10-progress)**2/.40))
        rear=self.rear_d+.16+1.05*(1-stock.smooth((f-.77)/.23))[...,None]
        distance=self.front_d+(rear-self.front_d)*interp[...,None]
        left=np.array([np.sin(np.radians(stock.LOW)),np.cos(np.radians(stock.LOW))])
        right=np.array([np.sin(np.radians(stock.HIGH)),np.cos(np.radians(stock.HIGH))])
        v=[distance[...,:1]*left/(self.planes[0]@left)]
        for i in range(3):v.append(distance[...,i:i+2]@self.inverse[i].T)
        v.append(distance[...,-1:]*right/(self.planes[-1]@right))
        def along(q):
            out=np.zeros(a.shape+(2,))
            for i,(lo,hi) in enumerate(zip(self.landmarks,self.landmarks[1:])):
                frac=np.clip((q-lo)/(hi-lo),0,1)
                out=out+(v[i+1]-v[i])*frac[...,None]
            return v[0]+out
        result=along(a)
        for turn in self.landmarks[1:-1]:
            b=self.half_bevel
            weight=np.clip((a-turn+b)/(2*b),0,1)[...,None]
            fillet=(1-weight)**2*along(turn-b)+2*weight*(1-weight)*along(turn)+weight**2*along(turn+b)
            result=np.where((np.abs(a-turn)<b)[...,None],fillet,result)
        return result

    def skin(self,f,a,offset=0):
        values=self.yz(f,a)
        values=values+offset*stock.norm(values)
        return np.stack(np.broadcast_arrays(-1114+75*np.asarray(f),self.side*(470+values[...,0]),78+values[...,1]),axis=-1)

    def outside(self,f,a):
        return -1114+75*np.asarray(f),np.linalg.norm(self.yz(f,a),axis=-1)

    def point(self,x,a,r):
        # Radial rows on the END FACE must use the actual angle of that
        # manufactured corner, not its fixed atlas parameter. The liner is a
        # separate rolled arc; it spans the same physical end angles.
        v=self.yz(0,a)
        at=np.degrees(np.arctan2(v[...,0],v[...,1]))
        return super().point(x,at,r)

    def skin_patch(self,a0,a1):
        # Guarantee the narrow rolled transitions and their tangent normals
        # have sampled geometry on both sides, rather than a broad Phong smear.
        super().skin_patch(a0,a1)


if __name__=="__main__":
    stock.OUT=stock.OUT/"r1"
    stock.Endframe=PlanarEndframe
    stock.main()
