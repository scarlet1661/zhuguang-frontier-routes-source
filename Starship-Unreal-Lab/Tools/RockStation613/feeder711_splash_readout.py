"""Read ore/ground boundary contrast on matched Shipping frames, with a modelled guard mask."""
import numpy as np
from PIL import Image
from feeder711_splash import out,base,game,triangles_from_obj
from left_face699 import first_hits,ue_basis,xyz


def measure(h):
    obj=out/'splash.obj'
    assert game.digest(obj)==game.read(out/'input.json')['obj']['sha256']
    tris,groups=triangles_from_obj(obj)
    scene={k:tris[groups==k] for k in np.unique(groups)}
    rect=tuple(round(v*h/720) for v in (833,173,862,201))
    x,y,X,Y=rect
    r=game.read(out/str(h)/'captures.json')
    s=next(s for s in r['samples'] if s['file']=='berth-wide.png')
    axes=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
    args=(xyz(s['siteCameraCm'])/100,axes,(h*8/9)/np.tan(np.deg2rad(s['fov']/2)),np.arange(x,X)+.5,np.arange(y,Y)+.5,h)
    _,owner,_=first_hits(scene,*args)
    without={k:v for k,v in scene.items() if k!='stream'}
    _,back,_=first_hits(without,*args)
    ore=owner==list(scene).index('stream')
    plate=owner==list(scene).index('splash')
    masks={}
    for label,M in [('all',np.ones_like(plate)),('againstGuard',plate)]:
        pairs=[]
        for dr,dc in ((-1,0),(1,0),(0,-1),(0,1)):
            for i,j in zip(*np.where(ore)):
                u,v=i+dr,j+dc
                if 0<=u<ore.shape[0] and 0<=v<ore.shape[1] and not ore[u,v] and M[u,v]:
                    pairs.append((i,j,u,v))
        masks[label]=pairs
    results={}
    for label,d in [('stock',base),('guard',out)]:
        with Image.open(d/str(h)/s['file']) as im:
            a=np.asarray(im.convert('L').crop(rect),dtype=float)
        results[label]={}
        for key,indices in masks.items():
            values=[abs(a[i,j]-a[u,v]) for i,j,u,v in indices]
            results[label][key]=dict(pairs=len(indices),medianDelta=float(np.median(values)) if values else None)
    return dict(projectedOre=int(ore.sum()),plateVisible=int(plate.sum()),
        guardBehindOre=int((ore & (back==list(without).index('splash'))).sum()),boundaries=results)


if __name__=='__main__':
    result={str(h):measure(h) for h in (720,1080)}
    game.write(out/'guard-readout.json',result)
    print(result)
