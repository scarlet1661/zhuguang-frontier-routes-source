"""Test if the last change of forward-belly normals can be seen in the measured views."""
from geometry import *
from math import tan,radians
from raking import CASES,capture
def scan(row,case,faces):
    m,v,ids,n,a,rv=surface(row,'SM_K01_ForwardShell829')
    eye,aim,fov,_=case
    look=np.array(aim,dtype=float)-eye;look/=np.linalg.norm(look)
    right=np.cross([0.,0,1],look);right/=np.linalg.norm(right)
    up=np.cross(look,right)
    rel=v-eye
    xyz=rel@np.stack([right,-up,look]).T
    depth=xyz[:,2];positive=depth[ids].min(1)>1.
    projection=xyz[:,:2]/np.maximum(depth,1.e-6)[:,None]*640/tan(radians(fov*.5))+[640,360]
    candidate=ids[faces]
    if not positive[faces].any():return 'outside',0
    bb=projection[candidate[positive[faces]]]
    x0,y0=np.maximum(np.floor(bb.min(axis=(0,1))).astype(int)-1,0)
    x1,y1=np.minimum(np.ceil(bb.max(axis=(0,1))).astype(int)+1,[1280,720])
    if x0>=x1 or y0>=y1:return 'outside',0
    pts=projection[ids]
    low=pts.min(1);high=pts.max(1)
    hit=positive & (low[:,0]<=x1)&(high[:,0]>=x0)&(low[:,1]<=y1)&(high[:,1]>=y0)
    grid_y,grid_x=np.mgrid[y0:y1:.5,x0:x1:.5]+.25
    winner=np.full(grid_x.shape,-1);z=np.zeros(grid_x.shape)
    for i in np.flatnonzero(hit):
        p,q,r=pts[i];ab=q-p;ac=r-p;det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<1.e-9:continue
        u=((grid_x-p[0])*ac[1]-(grid_y-p[1])*ac[0])/det
        b=((grid_y-p[1])*ab[0]-(grid_x-p[0])*ab[1])/det
        h=1-u-b
        near=h/depth[ids[i,0]]+u/depth[ids[i,1]]+b/depth[ids[i,2]]
        wins=(h>=0)&(u>=0)&(b>=0)&(near>z)
        z[wins]=near[wins];winner[wins]=i
    count=int(np.isin(winner,faces).sum())
    return ('visible' if count else 'occluded'),count
def run():
    new=Path(g.read(OUT/'selected-assets.json')['directory'])
    old=Path(g.read(OUT/'selected-assets.json')['base'])
    assert old.name=='0cfd2093b9bf'
    region=next(q for q in g.read(OUT/'wide-survey/SM_K01_ForwardShell829.json') if q['face']==1664)
    row=sources()['SM_K01_ForwardShell829']
    cases={**{k:v for k,v in CASES.items() if k!='belly'},**{k:v for k,v in g.read(OUT/'details.json').items() if k!='fore-belly'}}
    report={}
    for name,case in cases.items():
        status,subsamples=scan(row,case,np.array(region['faceIds']))
        reuse=status!='visible' and name!='opposite'
        if not reuse:capture(new,{name:case})
        report[name]=dict(status=status,visibleSubsamples=subsamples,subsamplesPerPixel=4,mount=old.name if reuse else new.name)
        print(name,report[name],flush=True)
    g.write(OUT/'reuse-views.json',dict(final=new.name,parent=old.name,views=report))
if __name__=='__main__':
    from raking import rig,acceptance_session
    rig.art.use_host_shell()
    with rig.art.background_scope(OUT,task='Verify visible consequences of forward-sheet normal preservation'),acceptance_session():run()
