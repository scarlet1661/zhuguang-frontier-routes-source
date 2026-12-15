from pathlib import Path
import math, json, sys, numpy as np,hashlib
from flare_check import profiles,scope,OUT,HERE
p=HERE.parents[2]/'交付包/Antigravity-逐光美术/K01-FIRSTHAUL-LANDING-FRAME'
assert hashlib.sha256((p/'landing_frame.py').read_bytes()).hexdigest()=='fa609d907d9ef146dba866cc23312d5cf9d51b81b9a7b947edc3c62086f1667c'
sys.path.insert(0,str(p))
from landing_frame import frame

def optics(rows,ang=-9,deck=-1.655):
    marks=dict(mark=[0,0,deck],beyond=[67,0,deck],corner=[15,14,deck],shed=[125.,0.,18.],mountain=[3300.,0.,265.])
    return frame(rows.tolist(),marks,[7.25,0,1.87,math.radians(ang)],math.radians(96.),16/9,[.32,.063,.68,.5])
def ease(t):
    t=np.clip(t,0,1)
    return t*t*(3.-2.*t)
def path162(a,m=.198,span=12.,end=34.):
    q=a.copy()
    q[:,1]=-300.*ease(q[:,3]/120.)
    q[:,4]=-m*ease((120.-a[:,3])/span)*ease((a[:,3]-12.)/end)
    return q

def report(rows):
    q=rows[(rows[:,0]==60.)&(rows[:,1]==0),2:]
    before=path162(q)
    assert np.max(np.abs(np.diff(q[:,4])/np.diff(q[:,0])))<.16
    data=dict(source=hashlib.sha256((HERE/'glideslope.inl').read_bytes()).hexdigest(),
              camera='K01 725 0 187 cm, 96 deg horizontal by 16:9',
              measure='continuous time in central window .32 .. .68 / .063 .. .5 before occlusion; pitch relative to hull')
    for angle in (-9,-8,-11):
        a=optics(before,angle);b=optics(q,angle)
        data[str(angle)]={'legacy162':a,'proposed':b}
        print(angle,[(k,round(a[k]['longest'],2),round(v['longest'],2))for k,v in b.items()])
        assert b['mark']['longest']>15. and b['mark']['longest']>a['mark']['longest']+8
        assert b['beyond']['longest']>22. and b['shed']['seconds']>22.
    (OUT/'lookout'/'landing_sight.json').write_text(json.dumps(data,indent=2),'utf-8')
if __name__=='__main__':report(profiles())
