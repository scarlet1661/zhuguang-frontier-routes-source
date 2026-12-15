"""Offline gate for new ship forms. Signed component samples in vessel cm.
The original cockpit glass bounds the field, not a cut-out in an artist render.
"""
import numpy as np
import json,hashlib,sys,importlib.util
from pathlib import Path
from rib_loft import LAB,OUT,HERE,CACHE,frames,stays,collect,catalog
def utility(label,file,sha):
    p=LAB.parent/'交付包/Antigravity-逐光美术'/('K01-FIRSTHAUL-'+label)/(file+'.py')
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise RuntimeError('delivery changed: '+str(p))
    decl=importlib.util.spec_from_file_location(file,p)
    module=importlib.util.module_from_spec(decl)
    decl.loader.exec_module(module)
    return module
ef=utility('EYE-FRUSTUM','eye_frustum','183eec3261c6038efb1d5d24221593e449f195ac2c785be2d28e5f4aaab7201f')
ld=utility('LOFT-DELTA','loft_delta','26f22c785a792d3748a35f8f022c4eb6ca63440864450abd78936ef435fef781')
def tri(geom):
    return np.vstack([g.xyz for g in geom]).astype('f8')
def frusta(structure,hardware,angles=(0,-49,49),w=960):
    parts=[*hardware,*structure]
    glass=[s for s in parts if s.name[-5:]in ('01821','01822','01823')]
    other=[s for s in parts if s.name[-5:]not in ('01821','01822','01823')and s.p[:,0].max()>500]
    for yaw in angles:
        t=np.radians(yaw)
        vec=np.array([[np.cos(t),np.sin(t),0],[-np.sin(t),np.cos(t),0],[0,0,1]])
        params=((725.,0.,187.),vec,96,w,w*9//16)
        a,_=ef.raster(tri(glass),*params)
        b,_=ef.raster(tri(other),*params)
        yield yaw,np.isfinite(a)&~np.isfinite(b),params

def visible(geom,frusta):
    out=[]
    for yaw,openpix,p in frusta:
        a,id=ef.raster(tri(geom),*p)
        bad=openpix&np.isfinite(a)
        out.append([yaw,int(openpix.sum()),int(bad.sum())])
    return out
def roll(d):
    c,s=np.cos(np.radians(d)),np.sin(np.radians(d))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def pose():
    table=catalog()
    kit={s.name[7:]:s for s in collect(table,[k for k in table if k.startswith(('SM_K01_Roof','SM_K01_Flush','SM_K01_ServiceController','SM_K01_ServicePump'))])}
    # Ship-relative at install time; transforms follow WayfarerMechanisms::RoofPose.
    def geo(k,at,angle=0,scale=1.):
        g=kit[k]
        return ((g.xyz-g.pivot)*scale)@roll(angle).T+at
    for x in np.linspace(0,1,9):
        yield 'skin',kit['FlushSkin'].xyz+[-83*x,1.25 if x else 0,0]
        for i in range(4):
            yield 'rail',geo('RoofFlight'+str(i),[365,-342.3-33.7*x-i*(2.85+1.05*x),200],0,[1.,.64,1.])
    # Frame tilt and payout are two distinct intervals.
    ease=lambda x:np.clip(x,0.,1.)**2*(3.-2.*np.clip(x,0.,1.))
    for x in np.linspace(.62,1,23):
        tilt=-9*ease((x-.62)/.15)
        L=0
        for i in range(4):
            if i:L+=89.446*ease((x-.69-.08*(i-1))/.15)
            yield 'flight',geo('RoofFlight'+str(i),[365,-376,200]+roll(tilt)@[0,-i*3.9,-L],tilt,[1.,.64,1.])
    for a in np.linspace(0.,60.,10):
        for k in ['RoofLid','RoofLidBack']:
            yield 'hatch',geo(k,[236,-322.7815,-57],a)
    for t in np.linspace(0.,1.,9):
        yield 'device',geo('ServiceController',[197,-323.3222-38.5*t,-33.0635],30,[.72,.8,.77])
    yield 'jet',tri([g for g in stays()if g.name in ['part_%05d'%i for i in range(2525,2531)]])
def hazards(geom,poses):
    fixed=tri(geom)
    # Test only actual new geometry against the protected component motions.
    # No subtraction of any legacy contact. Co-planar contact is not penetration.
    hits={}
    for name,acc in poses.items():
        moving=np.vstack(acc).astype('f8')
        lo=moving.min((0,1));hi=moving.max((0,1))
        sub=fixed[((fixed.max(1)>=lo)&(fixed.min(1)<=hi)).all(axis=1)]
        if not len(sub):continue
        other=ld.analyze_arrays(np.empty((0,3,3)),sub,moving,np.zeros(len(moving),dtype=np.int32))
        if other['status']!='ok':raise ValueError(str(other)[:190])
        if not other['passed']:
            r=other['new_penetrations']
            hits[name]=[r['count'],np.array(r['worst_event']['p0_cm']).round(2).tolist()]
    return hits
def gasses():
    """Reserve the entire width of each full power card in any orientation."""
    from press_die import M
    for x,y,z,sg in [(611,324.6,223,0),(397,282,319,1),(345,282,-68,-1),(-981,265,353,1),(-981,265,-62,-1),(-985,639,161,0)]:
        for s in [1,-1]:
            shape=M.cylinder(235,33,33,32).rotate([0 if sg==1 else 180 if sg else -s*90,0,0]).translate([x,y*s,z])
            d=shape.to_mesh64()
            yield d.vert_properties[d.tri_verts]
def perspective(station,target,horizontal=36,w=1408):
    look=np.array(target,dtype=float)-station
    look/=np.linalg.norm(look)
    right=np.cross([0.,0.,1.],look)
    right/=np.linalg.norm(right)
    up=np.cross(look,right)
    axes=np.array([look,right,up])
    return station,axes,horizontal,w,int(w*9/16)
def layers(groups,view):
    # The first two distinct bodies with surfaces facing the camera.
    eye,axes,hfov,w,h=view
    a,b=np.full((2,h,w),np.inf)
    u,v=np.zeros((2,h,w),dtype=np.int32)
    for k,g in enumerate(groups,1):
        if len(g)==0:continue
        t=tri(g)
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        q=t[np.sum((t[:,0]-eye)*n,axis=1)<0]
        if not len(q):continue
        z,_=ef.raster(q,*view)
        nearer=z<a
        second=(z<b)&~nearer
        b[second]=z[second];v[second]=k
        b[nearer]=a[nearer];v[nearer]=u[nearer]
        a[nearer]=z[nearer];u[nearer]=k
    return a,b,u,v
def scan(body,original,fixed,views,tol=.26):
    sc=utility('SEAM-CHECK','seam_check','3bd6b87cee8108ffedcaa8ce05493e7be9098c33f56e6af05b756f63fb8e3d2e')
    keys=['sky','original']+[g.name for g in body]
    patches=[]
    same=[]
    for j,view in enumerate(views):
        groups=[original+fixed]+[[g]for g in body]
        old=layers([groups[0]],view)[0]
        a,b,u,v=layers(groups,view)
        delta=np.count_nonzero(np.isfinite(a)^np.isfinite(old))
        same.append(round(100*(1.-delta/np.isfinite(old).sum()),3))
        res=sc.inspect(a[None],b[None],u[None],v[None],tol_cm=tol,min_pixels=12)
        eye,axes,hfov,w,h=view
        for p in res['patches']:
            x,y=p['representative_px'];z=a[y,x]
            world=eye+z*(axes[0]+((x+.5-w/2)*axes[1]+(h/2-y-.5)*axes[2])*np.tan(np.radians(hfov)*.5)*2./w)
            patches.append([j,list(map(keys.__getitem__,p['pair'])),p['pixels'],world.round(2).tolist(),p['gap_cm']['median']])
    return same,patches
def mainviews():
    return [
        perspective([-2550,2310,1584],[-261,0,148],45,1728),
        perspective([2356,2600,888],[0,0,108],46,1728),
        perspective([2310,-2820,912],[0,0,108],46,1728),
        perspective([0,12,3876],[0,0,56],54,1728),
        perspective([600,1720,-1940],[-83,0,0],52,1728),
        perspective([-2400,67,488],[-940,0,102],59,1472)]
def model():
    from cladding import fixed
    return fixed()
def study():
    geom=model()
    old=list(frames().values());hardware=list(stays())
    results={}
    if 'panels' not in sys.argv:
        views=list(frusta(old,hardware,[0,-49,49,-76,76],w=1280))
        samples={}
        for k,v in pose():samples.setdefault(k,[]).append(v)
        samples['jetRadius']=list(gasses())
        results.update(sight=visible(geom,views),contacts=hazards(geom,samples))
    if 'fit' not in sys.argv:
        a,b=scan(geom,old,hardware,mainviews())
        results.update(silhouette=a,close=b)
    print(str(results)[:533],flush=True)
    if 'write' in sys.argv:
        (CACHE/'skin-check.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':study()
