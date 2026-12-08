"""Fit the K-01 dorsal hatch and vent seats to one sampled mould line (ship cm)."""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import os
import shutil
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01DorsalGrilles'))
import grilles as g
from grilles import AXIS, KEY, Roof, game, geom, landing, taper, raking, acceptance_session

OUT=g.E/HERE.name
BASE=Path(game.read(g.OUT/'selected-assets.json')['directory'])
VENT=g.octagon(-411.,-145.,111.,332.,12.,10.)
SILVER=g.octagon(-1012.,-863.,-106.5,106.5,10.,10.)


class RoofSkin:
    def __init__(self,row):
        self.stock=Roof(geom.f.batch_models(g.STOCK,{KEY})[KEY],row['pivotCm'])
        self.height=lru_cache(maxsize=None)(self.stock.hit)

    def surface(self,xy):
        x=xy[:,0]; y=abs(xy[:,1])
        hull=np.array([self.height(a,b) for a,b in zip(x,y)])
        # The already-installed central liner rises a little above the primary hull.
        crown=4.2*taper.smoothstep((x+852)/100)*taper.smoothstep((-413-x)/70)*taper.smoothstep((150-y)/48)
        hull=hull+crown
        d=g.offsets(np.column_stack((x,y)),VENT)
        datum=374.-.063*(x+406.)-.17*(y-113.)-2.4
        # Fair the surrounding skin into the installed grille depth. The
        # front edge shares its envelope with an independent maintenance lid.
        mix=taper.smoothstep((d+48.)/52.)*taper.smoothstep((-131.5-x)/13.5)
        seat=datum+1.5*np.tanh((hull-datum)/11.)
        return hull+(seat-hull)*mix


def pockets(m,p,lid,keep):
    extra=[];slots=[]
    vertices=np.concatenate((p,m['N'].reshape(-1,3,3)*[1,-1,1],
                             *[v.reshape(-1,3,2) for v in m['UV'].values()]),axis=2)
    for y in [-193.,193.]:
        loop=g.octagon(-799.,-757.,y-17.,y+17.,3.,3.)
        hit=(~lid)&np.isin(m['mat'],[0,1,2,7])&(p[:,:,2].min(1)>345.)
        for dim in range(2):
            hit&=(p[:,:,dim].min(1)<loop[:,dim].max())&(p[:,:,dim].max(1)>loop[:,dim].min())
        for i in np.flatnonzero(hit):
            inner,rest=g.clip(vertices[i],loop)
            if inner is None:continue
            keep[i]=False
            floor,sides=g.clip(inner,g.inset(loop,4.))
            for poly in [*rest,*sides,*([floor] if floor is not None else [])]:
                poly=poly.copy()
                poly[:,2]-=6.8*np.clip(g.offsets(poly[:,:2],loop)/4.,0.,1.)
                for j in range(1,len(poly)-1):
                    a=poly[[0,j,j+1]].copy()
                    n=np.cross(a[1,:3]-a[0,:3],a[2,:3]-a[0,:3])
                    if np.linalg.norm(n)<1e-6:continue
                    if np.any(g.offsets(a[:,:2],loop)>1e-5):
                        a[:,3:6]=g.unit(n if n[2]>0 else -n)
                    extra.append(a);slots.append(m['mat'][i])
    return extra,slots


def build():
    row=game.read(BASE/'recipe.json')['rows'][KEY]
    assert game.digest(Path(row['fbx']))==row['sha256']
    m=geom.f.batch_models(Path(row['fbx']))[KEY]
    tri=m['corners'].reshape(-1,3); xyz=m['V']*AXIS+row['pivotCm'];p=xyz[tri]
    world=xyz.copy();mat=m['mat']
    prev=game.read(g.BASE/'recipe.json')['rows'][KEY]
    oldtri=geom.f.batch_models(Path(prev['fbx']))[KEY]['corners'].reshape(-1,3)
    def faces(start,end):
        # Grilles cut triangles in the roof. The original uncut features
        # still have their stable vertex indices, but no longer their face IDs.
        ids=set(map(tuple,oldtri[start:end]))
        sel=np.fromiter((tuple(t) in ids for t in tri),bool,count=len(tri))
        assert sel.sum()==end-start
        return sel
    lid=faces(30141,32449)
    vi=np.unique(tri[lid])
    original=game.read(landing.BASE/'recipe.json')['rows'][KEY]
    before=geom.f.batch_models(Path(original['fbx']))[KEY]['V']*AXIS+row['pivotCm']
    d=landing.prev.edge_distance(before[vi,:2])
    skin=RoofSkin(row);q=xyz[vi,:2];z=skin.surface(q)
    local=np.interp(d,[0,.4,2.7,3.5,9.5,19.,58.],[-.25,.1,.6,.85,.05,1.35,2.2])
    stock=np.array([skin.height(x,abs(y)) for x,y in q])
    locks=(abs(q[:,0]+778.)<15)&(abs(abs(q[:,1])-193.)<11)
    local[locks]+=xyz[vi[locks],2]-stock[locks]-9.4
    world[vi,2]=z+local
    keep=np.ones(len(tri),bool)
    extra,slots=pockets(m,p,lid,keep)
    x,y,z0=xyz.T
    xy=np.column_stack((x,abs(y)))
    dist=g.offsets(xy,VENT)
    core=faces(39744,40178)|faces(40425,40891)
    seal=faces(39497,39744)|faces(40178,40425)
    hold=np.unique(tri[core])
    rim=np.unique(tri[seal])
    # Fixed painted deck surrounding each of the two wells.
    deck=np.unique(tri[np.isin(mat,[0,1,2,7])&~lid])
    deck=deck[(dist[deck]>-50)&(z0[deck]>270)&(x[deck]<-131.5)&(dist[deck]<14.)]
    v=deck
    ref=np.array([skin.height(a,b) for a,b in xy[v]])
    plane=374.-.063*(x[v]+406.)-.17*(abs(y[v])-113.)-2.4
    use=z0[v]>np.minimum(plane,ref)-6.
    v=v[use]
    blend=taper.smoothstep((dist[v]+49.)/29.)*taper.smoothstep((-131.5-x[v])/10.)
    depth_weight=taper.smoothstep((z0[v]-np.minimum(plane[use],ref[use])+6.)/5.)
    shift=skin.surface(xy[v])-z0[v]
    world[v,2]+=blend*depth_weight*np.clip(shift,-6.,6.)
    # Match the black reveal at its upper edge, retain the blade mounts below.
    plane=374.-.063*(x[rim]+406.)-.17*(abs(y[rim])-113.)-2.4
    depth=plane-z0[rim]
    delta=skin.surface(xy[rim])-plane
    world[rim,2]=z0[rim]+(1-taper.smoothstep(depth/9.))*delta
    world[hold]=xyz[hold]
    # The metal rim at the tail retains support. Form the last strip of white
    # deck over its bearing, leaving the dark opening and all five leaves clear.
    silver=np.unique(tri[(mat==1)&(p[:,:,0].min(1)<-859.)&(p[:,:,0].max(1)>-1016.)&(p[:,:,2].min(1)>342.)])
    ds=g.offsets(xyz[silver,:2],SILVER)
    use=(ds>-.01)&(ds<9.51)&(abs(y[silver])<107.)
    v=silver[use];ds=ds[use];q=xyz[v,:2]
    width=q-np.array([-937.5,0.])
    w=taper.smoothstep(ds/9.5)
    world[v,:2]-=g.unit(width)*w[:,None]*1.8
    mould=skin.surface(world[v,:2])
    # The final rolled edge bears on the installed silver lip.
    world[v,2]=(1-w)*mould+w*(g.plane(world[v,0])+.12)
    # Some imported trim triangles are effectively edges when seen from above.
    # Carry the middle point with the endpoints, preserving their original fold.
    st=tri[np.isin(tri,deck).any(1)]
    xyedge=xyz[st,:2]
    edges=np.roll(xyedge,-1,axis=1)-xyedge
    lengths=(edges**2).sum(2)
    area=abs(edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0])
    for t,n in zip(st[area<lengths.max(1)*.00012],lengths.argmax(1)[area<lengths.max(1)*.00012]):
        a,b,c=t[n],t[(n+1)%3],t[(n+2)%3]
        leg=xyz[b,:2]-xyz[a,:2]
        if leg@leg<1.e-8:continue
        u=np.clip((xyz[c,:2]-xyz[a,:2])@leg/(leg@leg),0.,1.)
        world[c,2]=xyz[c,2]+(1-u)*(world[a,2]-xyz[a,2])+u*(world[b,2]-xyz[b,2])
    assert np.array_equal(world[hold],xyz[hold])
    assert np.allclose(world[vi[locks],2]-z[locks],local[locks])
    with patch.object(g,'OUT',OUT):
        output=g.record(row,m,world,keep,extra,slots)
    game.write(OUT/'model/row.json',output)
    lid_edge=np.isclose(d,3.5,atol=.002)
    stats=dict(lidFaces=int(lid.sum()),hardwareSamples=int(locks.sum()),untouchedVaneFaces=int(core.sum()),
               previousLipMedianCm=float(np.median(xyz[vi[lid_edge],2]-z[lid_edge])),newLipCm=.85,
               newCrownCm=2.2,formedCatchRecesses=2,silverDeckOverlapAddedCm=1.8)
    game.write(OUT/'geometry.json',stats)
    print(stats,flush=True)


if __name__=='__main__':
    if sys.argv[1]=='model':build()
    else:
        if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        raking.rig.art.use_host_shell()
        with raking.rig.art.background_scope(OUT,task='Fit dorsal skin and intake frames'),acceptance_session():
            if sys.argv[1]=='stage':landing.stage(OUT,BASE,HERE,'z'*182+'K01DorsalMould_170_P')
            elif sys.argv[1]=='capture':landing.capture(OUT,BASE,g.OUT)
            elif sys.argv[1]=='install':
                mount=Path(game.read(OUT/'selected-assets.json')['directory'])
                for view in ('top','stern'):
                    assert game.read(OUT/'raking'/mount.name/view/'capture_summary.json')['mountFilesSha256']==game.digest(mount/'mounted/files.json')
                landing.install(OUT,g.OUT)
            else:raise ValueError(sys.argv[1])
