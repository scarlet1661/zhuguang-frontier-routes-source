"""Meter layout on the real Stellar frames. The drawing is a site survey, not a client capture.
Only the two surface contracts are in scope. FBX read-only, no app or desktop launch.
"""
from pathlib import Path
import math, json, re, hashlib
LAB=Path(__file__).resolve().parents[2]
TFH=Path(__file__).resolve().parent
E=LAB/'Automation/Evidence/K01FirstHaul/lookout'
import numpy as np,types,sys
f=Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/scripts/addons_core/io_scene_fbx')
mod=types.ModuleType('port_fbx')
mod.__path__=[str(f)];sys.modules['port_fbx']=mod
from port_fbx.parse_fbx import parse
def pick(n,key):return next(e for e in n.elems if e.id==key.encode())
def meshes(f):
    root,_=parse(str(f))
    for g in pick(root,'Objects').elems:
        if g.id!=b'Geometry' or g.props[-1]!=b'Mesh':continue
        v=np.array(pick(g,'Vertices').props[0]).reshape(-1,3)
        u=np.array(pick(g,'PolygonVertexIndex').props[0])
        yield v,u
def islands(poly):
    v,u=poly
    v=v*np.array([1.,-1.,1.])
    p=np.arange(len(v),dtype=int)
    def root(k):
        while p[k]!=k:k=p[k]
        return k
    for i,j in zip(u,u[1:]):
        if i>=0:p[root(i)]=root(j if j>=0 else ~j)
    parts={}
    for j in range(len(v)):parts.setdefault(root(j),[]).append(j)
    return [v[index] for index in parts.values()]
def bounds(v):return np.r_[v.min(0),v.max(0)]

from surface_layout import lots,routes,infill,sidings
def district(mine):
    code='AGP005B' if mine else 'AGP005'
    path=LAB/'SourceData/SurfacePorts162'/code
    fab=json.loads((path/'base-manifest.json').read_bytes())
    fix=json.loads((path/'fix-manifest.json').read_bytes())
    authored=fab['interface_ue_cm']
    assert authored['pad']['half']==[7000,6000,25] and authored['roverHome'][:2]==[0,2800]
    groups=[]
    for sub in (('Yard','Ridges') if mine else ('Farm','Hills')):
        g=next(p for p in fix['replacesInBase']+fab['pieces'] if p['name'].endswith('Vista'+sub))
        file=path/g['fbx']
        assert hashlib.sha256(file.read_bytes()).hexdigest()==g['sha256'],file
        points=[s for mesh in meshes(file) for s in islands(mesh)]
        b=bounds(np.concatenate(points))
        assert max(abs(b-np.array(g['boundsMinLocal_ue_cm']+g['boundsMaxLocal_ue_cm'])/100))<.002,(g['name'],b)
        groups.append(points)
    return authored,groups
def camera(d,w=140,hfov=86):
    return 960.*w/d/math.tan(math.radians(hfov/2))
def terrain(mine):
    cat=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    c=(cat/'WayfarerStellar.cpp').read_text('utf-8-sig')
    b=('mining_moon' if mine else 'agri_world')
    name=('mine_surface' if mine else 'agri_surface')
    row=next(x for x in c.splitlines() if 'TEXT("'+b+'"),FVector3d(' in x)
    cx,cy,cz,r=map(float,re.findall(r'-?\d+(?:\.\d*)?',row.split('FVector3d(')[1]))
    src=next(x for x in c.splitlines() if 'Add(TEXT("'+name+'")' in x)
    hh=float(re.search(r'Radius\+([.0-9]+)',src).group(1))
    gate=float(re.findall(r'Radius\+([.0-9]+)',src)[1])
    if mine:
        n=next(x for x in c.splitlines()if 'const auto MineUp=' in x)
        up=np.array([float(z) for z in n.split('FVector3d(')[1].split(')')[0].split(',')]);up/=np.linalg.norm(up)
        assert 'MineUp' in src
    else:
        assert 'FVector3d(0,Green.Radius+' in src
        up=np.array([0.,1.,0.])
    seed=np.array([0.,0.,1.]) if abs(up[2])<.9 else np.array([1.,0.,0.])
    back=seed-up*(up@seed);back/=np.linalg.norm(back)
    mat=np.stack([-back,np.cross(up,back),up])
    ctr=np.array([cx,cy,cz])
    assert np.allclose(mat@mat.T,np.eye(3))
    return dict(name=name,body=b,radius=r,approach_gate=gate,origin=ctr+up*(r+hh),axes=mat,ctr=ctr,h=hh)
def conflict(a,b,tol=0.):
    return min(a[2]-b[0],b[2]-a[0],a[3]-b[1],b[3]-a[1])>tol
def distances(a,b,pt):
    v=b-a
    t=np.clip((pt-a)@v/(v@v),0,1)
    return float(np.linalg.norm(pt-(a+t*v)))
def scope(mine,original=False):
    if not original:scope(mine,True)
    a,clouds=district(mine);ctx=terrain(mine)
    r=ctx['radius']
    lot=lots(mine);roads=routes(mine)
    geom=np.array([bounds(x) for layer in clouds for x in layer])
    blockers=geom[:,[0,1,3,4]]
    if original:
        # First survey from 161 retains all the original FBX; check each contact.
        lot=infill(mine);roads=sidings(mine)
        if mine:roads=[(c,w,[(80.1,133),(91,133)] if p[0]==(67.1,133) else p)for c,w,p in roads]
    else:
        # The signed source FBX are retained for comparisons only. Recheck the
        # entire new set against each other, the pad and the flight corridor.
        blockers=np.array([(-70.25,-60.25,70.25,60.25)])
    surfaces=[row[1:5] for row in lot]
    for i,box in enumerate(surfaces):
        for q in (*surfaces[:i],*blockers,(-310,-13,70,13),(-70,-60,70,60)):
            assert not conflict(box,q),(box,q)
        for x,y in ((box[0],box[1]),(box[2],box[3])):
            pt=ctx['origin']+np.array([x,y,-2.08])@ctx['axes']
            assert np.linalg.norm((pt-ctx['origin'])@ctx['axes'].T-[x,y,-2.08])<.00002
    # Buffer against crossing a through building, including the mouths of both gates.
    for code,width,path in roads:
        for f,g in zip(path,path[1:]):
            u=np.array(f);v=np.array(g)
            for q in ([*blockers,*map(np.asarray,surfaces)] if not original else blockers):
                if not original and code!='lorry' and any(np.all(t>=q[:2]) and np.all(t<=q[2:]) for t in (u,v)):continue
                if not original and min(np.linalg.norm(np.clip(z,q[:2],q[2:])-z) for z in (u,v))<=.01:
                    assert not any(np.all((z>q[:2]+.01)&(z<q[2:]-.01))for z in (u,v))
                    assert not np.all(((u+v)*.5>q[:2])&((u+v)*.5<q[2:]));continue
                if not original:
                    # Square, not disk, ends. The extended end is already
                    # validated against the pad by terrain_frame.py.
                    axis=(v-u)/np.linalg.norm(v-u)
                    if (np.abs(axis)@((q[2:]-q[:2])*.5)+np.linalg.norm(v-u)*.5
                         <abs(((q[2:]+q[:2]-v-u)*.5)@axis)-.01):continue
                if not conflict((min(u[0],v[0])-width/2,min(u[1],v[1])-width/2,max(u[0],v[0])+width/2,max(u[1],v[1])+width/2),q):continue
                test=np.linspace(u,v,math.ceil(np.linalg.norm(u-v)*5)+1)
                delta=np.maximum(0.,np.maximum(q[:2]-test,test-q[2:]))
                assert min(np.linalg.norm(delta,axis=1))>=width/2+.1,(code,f,g,q)
    lo=np.array(a['hullMin'])*.01; hi=np.array(a['hullMax'])*.01
    assert np.all(lo[:2]>[-69.75,-59.75]) and np.all(hi[:2]<[69.75,59.75])
    def tangent(d):return d*d/(math.hypot(r+ctx['h'],d)+r+ctx['h'])
    stat=dict(id=ctx['name'],body=ctx['body'],radiusM=r,originM=ctx['origin'].tolist(),ueLocalUnit=ctx['axes'].tolist(),
        frameErrorLimitMetres=.00002,pad=[140,120],deckM=a['floorZ']/100,carrierEnvelopeM=(hi-lo).round(3).tolist(),
        slopeDropFromTangentM={str(x):tangent(x) for x in (70,350,2500,4000)},
        sizePixels1080At86={str(int(d)):round(camera(d),4) for d in (ctx['approach_gate']-ctx['h']+1.655,10000,2000,500,120)},
        flightCorridorM=[[-300,0,120],[0,0,120],[0,0,0]],buildings=lot,infrastructure=roads,
        limits="Survey of existing FBX geometry plus planned structures; independent of future stand assignment, ship sweep or pedestrian verification.")
    return stat,a,clouds if original else []
if __name__=='__main__':
    records=[scope(m)[0]for m in (0,1)]
    (E/'survey.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n','utf-8')
    print([(c['id'],c['radiusM'],c['sizePixels1080At86'])for c in records])
