"""In-seat occupancy of the actual pane silhouette. Compare both
the original retainers and the pressed retainers against the same frame."""
from windscreen_fit import NAME, e, mould
from hull_trial import ef,tri,hazards
from types import SimpleNamespace
from cladding import fixed,foundation,still
from rib_loft import OUT,js,write
import numpy as np

def look(yaw,pitch,w):
    a,b=np.radians([yaw,pitch])
    front=np.array([np.cos(a),np.sin(a),0.])
    right=np.array([-np.sin(a),np.cos(a),0.])
    up=np.array([0.,0.,1.])
    return [np.array([725.,0.,187.]),np.stack([front*np.cos(b)+up*np.sin(b),right,up*np.cos(b)-front*np.sin(b)]),96.,w,9*w//16]

def run():
    goods=foundation()+fixed()+still()
    panes=('01821','01822','01823')
    glass=tri([s for s in goods if s.name[-5:]in panes])
    frame=tri([s for s in goods if s.name[-5:]not in panes and s.p[:,0].max()>720])
    liner=next(t for k,t in e.model() if k==NAME)
    new,mask,seats=mould(liner)
    background=np.concatenate([frame,liner[~mask]])
    background=background[background[:,:,0].max(axis=1)>719.]
    neighbours=goods+[SimpleNamespace(xyz=q if k!=NAME else q[~mask],name=k)for k,q in e.model()]
    contacts={}
    bands=(new[mask][:,:,2].min(1)>221)
    for key,samples in [('top',new[mask][bands]),('posts',new[mask][~bands])]:
        lo,hi=samples.min((0,1)),samples.max((0,1))
        scope={}
        for g in neighbours:
            check=((g.xyz.max(1)>=lo)&(g.xyz.min(1)<=hi)).all(1)
            if check.any():scope.setdefault(g.name,[]).append(g.xyz[check])
        contacts[key]=dict(neighbours=list(scope),intersections=hazards([SimpleNamespace(xyz=samples)],scope))
        if contacts[key]['intersections']:raise ValueError((key,contacts[key]))
    numbers=[]
    for yaw,pitch in [(0,0),(46,5),(-46,5),(69,7),(-69,7),(0,19)]:
        target=look(yaw,pitch,1920)
        glazing,_=ef.raster(glass,*target)
        base,_=ef.raster(background,*target)
        rays=np.isfinite(glazing)&~np.isfinite(base)
        result=dict(yaw=yaw,pitch=pitch,aperture=int(rays.sum()))
        for k,t in [('before',liner),('after',new)]:
            z,_=ef.raster(t[mask].astype('f8'),*target)
            result[k]=int(np.count_nonzero(np.isfinite(z)&rays))
            result[k+'visible']=int((z<base).sum())
        numbers.append(result)
        print(result,flush=True)
    write(OUT/'lookout/glass-sweep.json',js(dict(segments=seats,contacts=contacts,fromGLB=e.digest(e.GLB),view=numbers)))
    if any(x['aperture']<1 or x['after']>0 for x in numbers):raise ValueError('New loss in glazing')
if __name__=='__main__':run()
