"""Taper the grille end of the K-01 dorsal inspection lid on the existing roof."""
from pathlib import Path
import os
import shutil
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01DorsalLanding'))
import landing
from landing import KEY, AXIS, Roof, game, geom, raking, acceptance_session

OUT=landing.OUT.parent/HERE.name
BASE=Path(game.read(landing.OUT/'selected-assets.json')['directory'])


def smoothstep(u):
    t=np.clip(u,0.,1.)
    return t*t*(3.-2.*t)


def planform(xy):
    x,y=xy.T
    # On either side of the short centre edge, ease into a diagonal returning
    # towards the grille's back corner. The two catch pockets sit aft of x=-700.
    shoulder=np.maximum(abs(y)-64.,0.)
    start=np.minimum(shoulder,25.)
    diagonal=.66*(start**2/50.+np.maximum(shoulder-25.,0.))
    xx=x-diagonal*smoothstep((x+700.)/287.)
    yy=y*(1.-.29*smoothstep((xx+700.)/287.))
    return np.column_stack((xx,yy))


def width_at(contour,x):
    a=contour
    b=np.roll(contour,-1,axis=0)
    cut=(a[:,0]>x)!=(b[:,0]>x)
    a,b=a[cut],b[cut]
    assert len(a)==2
    y=a[:,1]+(x-a[:,0])*(b[:,1]-a[:,1])/(b[:,0]-a[:,0])
    return float(np.ptp(y))


def build():
    row=game.read(BASE/'recipe.json')['rows'][KEY]
    src=Path(row['fbx'])
    assert game.digest(src)==row['sha256']
    mesh=geom.f.batch_models(src,{KEY})[KEY]
    tri=mesh['corners'].reshape(-1,3)
    xyz=mesh['V']*AXIS+row['pivotCm']
    # Resolve the lid group in its pre-landing FBX; the hull landing now
    # shares its paint slot with the underlying roof. Topology is identical.
    previous=game.read(landing.BASE/'recipe.json')['rows'][KEY]
    stock=geom.f.batch_models(Path(previous['fbx']),{KEY})[KEY]
    assert np.array_equal(tri.ravel(),stock['corners'])
    centres=(stock['V']*AXIS+row['pivotCm'])[tri].mean(1)
    mask=(landing.prev.edge_distance(centres[:,:2])>-.01)&(centres[:,2]>343)&np.isin(np.array(stock['slots'])[stock['mat']],['K01_Sage','K01_Graphite'])
    assert mask.sum()==2308
    vertices=np.unique(tri[mask])
    q=xyz[vertices,:2]
    target=planform(q)
    moving=(q!=target).any(1)
    vi=vertices[moving]
    assert not np.intersect1d(vi,tri[~mask]).size and xyz[vi,0].min()>-700.
    bare=Roof(dict(mesh,corners=tri[~mask].ravel(),sizes=mesh['sizes'][~mask],mat=mesh['mat'][~mask]),row['pivotCm'])
    old_floor=np.array([bare.hit(x,y) for x,y in q[moving]])
    new_floor=np.array([bare.hit(x,y) for x,y in target[moving]])
    v=mesh['V'].copy()
    v[vi,:2]=(target[moving]-row['pivotCm'][:2])/AXIS[:2]
    v[vi,2]+=(new_floor-old_floor)/AXIS[2]
    world=v*AXIS+row['pivotCm']
    active=mask & np.isin(tri,vi).any(1)
    old=mesh['V'][tri[active]]
    new=v[tri[active]]
    def cross(faces):
        return np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    n0,n1=cross(old),cross(new)
    flipped=(n0[:,2]*n1[:,2]<0)&(abs(n0[:,2])>1e-10)
    assert not flipped.any(),(flipped.sum(),np.flatnonzero(active)[flipped][:12])
    assert np.linalg.norm(n1,axis=1).min()>1e-12
    n0/=np.linalg.norm(n0,axis=1)[:,None]
    n1/=np.linalg.norm(n1,axis=1)[:,None]
    # Preserve authored splits at the seal while carrying the continuous
    # highlight around the new cheeks. Lock the original normals at the blend.
    axis=np.cross(n0,n1)[:,None,:]
    srcns=mesh['N'].reshape(-1,3,3)[active]
    rotated=srcns+np.cross(axis,srcns)+np.cross(axis,np.cross(axis,srcns))/(1+(n0*n1).sum(1)[:,None,None])
    keys=np.column_stack((old.reshape(-1,3).round(6),srcns.reshape(-1,3).round(6)))
    _,index=np.unique(keys,axis=0,return_inverse=True)
    normals=np.zeros((index.max()+1,3))
    np.add.at(normals,index,rotated.reshape(-1,3))
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    edited=normals[index].reshape(-1,3,3)
    fixed=~np.isin(tri[active],vi)
    edited[fixed]=srcns[fixed]
    doc=geom.fx.read(src)
    geo=next(t for t in doc['top'] if t.name=='Objects').one('Geometry')
    geo.one('Vertices').props[0]=geom.fx.array('d',v.ravel())
    layer=geo.one('LayerElementNormal')
    original=geom.fx.value(layer.one('Normals').props[0]).reshape(-1,3)
    ids=geom.fx.value(layer.one('NormalsIndex').props[0]).reshape(-1,3).copy()
    unique,index=np.unique(edited.reshape(-1,3),axis=0,return_inverse=True)
    ids[active]=len(original)+index.reshape(-1,3)
    layer.one('NormalsIndex').props[0]=geom.fx.array('i',ids.ravel())
    layer.one('Normals').props[0]=geom.fx.array('d',np.vstack((original,unique)).ravel())
    dst=OUT/'model'/(KEY+'.fbx')
    dst.parent.mkdir(exist_ok=True,parents=True)
    dst.write_bytes(geom.fx.write_bytes(doc))
    saved=geom.f.batch_models(dst,{KEY})[KEY]
    assert np.array_equal(saved['V'],v) and np.array_equal(saved['N'].reshape(-1,3,3)[~active],mesh['N'].reshape(-1,3,3)[~active])
    assert all(np.array_equal(saved[k],mesh[k]) for k in ('corners','sizes','mat'))
    assert all(np.array_equal(saved['UV'][k],uv) for k,uv in mesh['UV'].items())

    # Measure the real boundary where sage and the gasket meet, at the same
    # ship stations in both models; exclude the rings around the two locks.
    d=landing.prev.edge_distance(q)
    rim=vertices[np.isclose(d,34.65,atol=.003)]
    _,one=np.unique(xyz[rim,:2].round(3),axis=0,return_index=True)
    rim=rim[one]
    angle=np.arctan2(xyz[rim,1],xyz[rim,0]+632.5)
    rim=rim[np.argsort(angle)]
    widths={x:[round(width_at(k[rim,:2],x),2) for k in (xyz,world)] for x in [-778.,-645.,-535.,-490.]}
    assert abs(widths[-778.][0]-widths[-778.][1])<.01 and widths[-490.][1]<widths[-490.][0]*.78
    # Probe the inner rim triangle edges and centres, not only their corners.
    seal=(mesh['mat']==mesh['slots'].index('K01_Graphite')) & active
    g=world[tri[seal]]
    probes=np.vstack([g.mean(1),(g[:,0]+g[:,1])/2,(g[:,1]+g[:,2])/2,(g[:,2]+g[:,0])/2])
    gap=probes[:,2]-np.array([bare.hit(x,y) for x,y,_ in probes])
    assert gap.min()>2.,(gap.min(),probes[gap.argmin()])
    ii=rim[np.argmax(xyz[rim,0]+.6*xyz[rim,1])]
    jj=rim[np.argmax(xyz[rim,0]-.6*xyz[rim,1])]
    game.write(OUT/'model/row.json',dict(row,fbx=str(dst),sha256=game.digest(dst),parentFbx=row['sha256'],
        crownWitness=(world[[ii,jj]]-row['pivotCm']).tolist()))
    stats=dict(stationWidthsBeforeAfterCm=widths,affectedFaces=int(active.sum()),minimumSealDeckGapCm=float(gap.min()),sealSamples=len(probes))
    game.write(OUT/'geometry.json',stats)
    print(stats,flush=True)


if __name__=='__main__':
    if sys.argv[1]=='model':build()
    else:
        if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        raking.rig.art.use_host_shell()
        with raking.rig.art.background_scope(OUT,task='Inspect taper of K01 dorsal lid'),acceptance_session():
            if sys.argv[1]=='stage':landing.stage(OUT,BASE,HERE,'z'*179+'K01GrilleTaper_168_P')
            elif sys.argv[1]=='capture':landing.capture(OUT,BASE,landing.OUT)
            elif sys.argv[1]=='install':landing.install(OUT,landing.OUT)
            else:raise ValueError(sys.argv[1])
