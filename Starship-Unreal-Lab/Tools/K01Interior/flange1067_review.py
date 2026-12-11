"""Compare the same projected shoulder and locate the opposite entry feature in the fixed ship mesh."""
import json,re,sys
import numpy as np
from PIL import Image
from accept1038 import root,take
from optic1064_review import coordinates
from materials_drape1063_review import comparison
from surface1030 import load_meshes

def rim(zone):
    p,rows,client,_=take('flange67',zone)
    out={}
    for frame in rows[:2]:
        lum=np.asarray(Image.open(p/(frame[0]+'.png')).convert('RGB'))@np.array([.2126,.7152,.0722])
        x,y=coordinates(frame,254.10)
        r=np.hypot(x,y)
        vals=lum[(r>6.12)&(r<6.88)]
        out[frame[0]]={'pixels':len(vals),'mean':round(float(vals.mean()),2),
                       'median':round(float(np.median(vals)),2),'below10':int((vals<10).sum())}
    return out

def entry_hit(frame):
    # Pixel centre of the round feature at lower left in the 1920 x 1080 opposite-end view.
    ray_ends=[]
    for z in (247.,258.):
        x,y=coordinates(frame,z,(0,0))
        ray_ends.append(np.array([x[758,182],y[758,182],z]))
    a,b=ray_ends
    dr=(b-a)/np.linalg.norm(b-a)
    origin=np.array([float(s) for s in re.findall(r'[-+]?[\d.]+',frame[1])])
    hits=[]
    for k,(v,ix) in load_meshes(root.with_name('K01Interior1030')).items():
        t0=(v.min(0)-origin)/dr;t1=(v.max(0)-origin)/dr
        if np.minimum(t0,t1).max()>np.maximum(t0,t1).min()+.001:continue
        t=v[ix];e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0]
        h=np.cross(dr,e2);det=(e1*h).sum(1)
        inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-9)
        s=origin-t[:,0];u=inv*(s*h).sum(1)
        q=np.cross(s,e1);w=inv*(dr*q).sum(1);dist=inv*(e2*q).sum(1)
        ok=(abs(det)>1e-9)&(u>=0)&(w>=0)&(u+w<=1)&(dist>0)
        if ok.any():hits.append((float(dist[ok].min()),k))
    return sorted(hits)[:3]

if __name__=='__main__':
    old,new,tag=sys.argv[1:]
    rows=[('oblique-on',(430,195,1470,860),(656,315,1275,735),'斜看筒灯 · 对照外法兰从饰圈向顶板收回的坡面。'),
          ('service-on',(410,0,1500,1070),(540,39,1370,982),'维护距离 · 看三颗螺钉、内遮光圈与外肩的明暗层次。'),
          ('entry-opposite',(0,200,1520,1060),(155,598,455,937),'入口灯另一端 · 框内是顶板圆形细节，灯罩斜切端在右上。')]
    comparison(tag,'flange67',old,new,rows,'flange67')
    _,frames,client,_=take('flange67',new)
    result=dict(client=client,before=rim(old),after=rim(new),oppositeFixedMeshHits=entry_hit(frames[2]))
    (root/'review/H19-H22'/(tag+'-samples.json')).write_text(json.dumps(result,indent=2))
    print(result)
