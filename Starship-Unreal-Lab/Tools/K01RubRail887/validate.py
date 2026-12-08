"""Measure the actual exported parts at common cross-sections in ship centimetres."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from rail_stock import CASES,KEY,OUT,prior,np,json
from beam_sections import cut
def bands(case,key):
    mesh,row,_=prior.load(case,key);f=np.asarray(mesh.faces);s=np.asarray(mesh.slots)
    g=prior.islands(f[:,:,:3]);result={}
    for i in np.unique(g):
        mask=g==i;v=f[mask,:,:3];lo=v.min((0,1));hi=v.max((0,1))
        if key==KEY:take=500<hi[0]-lo[0] and lo[2]>-6 and hi[2]<95 and 0 in s[mask]
        else:take=hi[0]-lo[0]>650 and lo[2]<-30 and hi[2]<20 and hi[0]<-130
        if take:result[int(np.sign(v[0,0,1]))]=f[mask]
    assert len(result)==(2 if key==KEY else 1)
    return result
def section(rows,x):
    p=cut(rows,x)
    return np.array([p[:,2].min(),p[:,2].max(),abs(p[:,1]).max()])
def main():
    checks={}
    for key,base in CASES.items():
        old=bands(base,key);new=bands(HERE.name,key)
        for side,stock in old.items():
            changed=new[side]
            # MAIN884 cut the original beam at x=828 and lofted it into the nose.
            samples=[400.1,815.1,828.1,850.1] if key==KEY else [-845.1,-600.1]
            for x in samples:
                a,b=section(stock,x),section(changed,x)
                if x>=828:assert np.max(abs(a-b))<.02,(a,b)
                if x<800:assert b[1]-b[0]>a[1]-a[0]+4,(key,x,a,b)
                checks[f'{key}/{side}/{x}']=dict(before=a.round(3).tolist(),after=b.round(3).tolist())
            if side==1:
                # Longitudinal limits of the aft and forward rub rails on the
                # boarding side define the ends of the break at the doorway.
                assert np.allclose([stock[:,:,0].min(),stock[:,:,0].max()],[changed[:,:,0].min(),changed[:,:,0].max()],atol=.005)
    (OUT/'sections.json').write_text(json.dumps(checks,indent=2))
    print(checks)
if __name__=='__main__':main()
