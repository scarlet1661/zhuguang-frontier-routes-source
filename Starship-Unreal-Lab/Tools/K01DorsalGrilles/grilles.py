"""Seat the two forward vane banks and the five-leaf aft cassette in the actual dorsal skin."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01DorsalTaper'))
import taper
from taper import landing,geom,game,Roof,AXIS,KEY,raking,acceptance_session

E=taper.OUT.parent
OUT=E/HERE.name
BASE=Path(game.read(taper.OUT/'selected-assets.json')['directory'])
STOCK=E/'K01FacetedShell828/stern-r1/fbx/part_02484.fbx'
ROOF_828=E/'K01FacetedShell828'
FINS_748=E/'Exterior748'

def octagon(x0,x1,y0,y1,cx,cy):
    return np.array([(x0+cx,y0),(x1-cx,y0),(x1,y0+cy),(x1,y1-cy),
                     (x1-cx,y1),(x0+cx,y1),(x0,y1-cy),(x0,y0+cy)],float)

def inward(loop):
    d=np.roll(loop,-1,axis=0)-loop
    return np.column_stack((-d[:,1],d[:,0]))/np.linalg.norm(d,axis=1)[:,None]

def offsets(xy,loop):
    return ((xy[:,None,:]-loop)*inward(loop)).sum(2).min(1)

def inset(loop,d):
    n=inward(loop)
    return loop+d*np.array([np.linalg.solve([n[i-1],n[i]],[1.,1.]) for i in range(len(n))])

def clip(poly,loop):
    """Keep face-corner attributes across every new cut in the roof."""
    rest=[]
    for p,n in zip(loop,inward(loop)):
        dist=(poly[:,:2]-p)@n
        dist[abs(dist)<1e-7]=0.
        if dist.min()>=0:continue
        if dist.max()<=0:return None,rest+[poly]
        a=[]; b=[]
        for i in range(len(poly)):
            j=i-1
            if dist[i]*dist[j]<0:
                q=poly[j]+(poly[i]-poly[j])*(dist[j]/(dist[j]-dist[i]))
                a.append(q);b.append(q)
            if dist[i]>=0:a.append(poly[i])
            if dist[i]<=0:b.append(poly[i])
        rest.append(np.array(b));poly=np.array(a)
    return poly,rest

def unit(v):
    return v/np.maximum(1.e-16,np.linalg.norm(v,axis=-1,keepdims=True))

def record(row,m,world,keep,extra,extra_slots,mat=None):
    """Keep source geometry/UV indices and shading on every untouched triangle."""
    src=Path(row['fbx'])
    face=m['corners'].reshape(-1,3)
    v=m['V'].copy()
    orig=v*AXIS+row['pivotCm']
    changed=(orig!=world).any(1)
    v[changed]=(world[changed]-row['pivotCm'])/AXIS
    active=changed[face].any(1)&keep
    oldnorm=m['N'].reshape(-1,3,3); normal=oldnorm.copy()
    if active.any():
        old=m['V'][face[active]];new=v[face[active]]
        def direction(p):return unit(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]))
        a,b=direction(old),direction(new)
        axis=np.cross(a,b)[:,None,:];srcn=oldnorm[active]
        cos=(a*b).sum(1)
        assert cos.min()>-.94,(row['part'],cos.min(),np.flatnonzero(active)[cos<-.94][:30])
        shifted=srcn+np.cross(axis,srcn)+np.cross(axis,np.cross(axis,srcn))/(1+cos[:,None,None])
        keys=np.column_stack((old.reshape(-1,3).round(7),srcn.reshape(-1,3).round(6)))
        _,ix=np.unique(keys,axis=0,return_inverse=True)
        sm=np.zeros((ix.max()+1,3));np.add.at(sm,ix,shifted.reshape(-1,3))
        shaded=unit(sm)[ix].reshape(-1,3,3)
        lock=~changed[face[active]]
        shaded[lock]=srcn[lock]
        normal[active]=shaded
    doc=geom.fx.read(src)
    geo=next(k for k in doc['top'] if k.name=='Objects').one('Geometry')
    def put(node,key,typ,values):node.one(key).props[0]=geom.fx.array(typ,np.asarray(values).ravel())
    def get(node,key):return geom.fx.value(node.one(key).props[0])
    add=np.asarray(extra).reshape(-1,3,10)
    savedtri=face[keep]
    rebuild=len(extra)>0 or not keep.all()
    if len(add):
        # Use indices already on the adjoining roof when a split lands on a vertex.
        apos=(add[:,:,:3]-row['pivotCm'])/AXIS
        newpos,inverse=np.unique(apos.reshape(-1,3).round(9),axis=0,return_inverse=True)
        bypos={tuple(p):i for i,p in enumerate(v.round(9))}
        aux=[];idx=[]
        for p in newpos:
            j=bypos.get(tuple(p))
            if j is None:j=len(v)+len(aux);aux.append(p)
            idx.append(j)
        v=np.vstack((v,np.array(aux).reshape(-1,3)))
        savedtri=np.vstack((savedtri,np.array(idx)[inverse].reshape(-1,3)))
    put(geo,'Vertices','d',v)
    if rebuild:
        encoded=savedtri.copy();encoded[:,-1]=~encoded[:,-1]
        put(geo,'PolygonVertexIndex','i',encoded)
        ed=np.sort(np.stack((savedtri,np.roll(savedtri,-1,axis=1)),axis=-1).reshape(-1,2),axis=1)
        put(geo,'Edges','i',np.sort(np.unique(ed,axis=0,return_index=True)[1]))
    uvnum=0
    for layer in geo.kids:
        if layer.name=='LayerElementNormal':
            buf=get(layer,'Normals').reshape(-1,3)
            idx=get(layer,'NormalsIndex').reshape(-1,3).copy()
            if active.any():
                new,i=np.unique(normal[active].reshape(-1,3),axis=0,return_inverse=True)
                idx[active]=len(buf)+i.reshape(-1,3);buf=np.vstack((buf,new))
            if len(add):
                new,i=np.unique((add[:,:,3:6]*[1,-1,1]).reshape(-1,3),axis=0,return_inverse=True)
                idx=np.r_[idx[keep].ravel(),len(buf)+i];buf=np.vstack((buf,new))
            else:idx=idx[keep]
            put(layer,'Normals','d',buf);put(layer,'NormalsIndex','i',idx)
        elif layer.name=='LayerElementUV' and rebuild:
            buf=get(layer,'UV').reshape(-1,2)
            idx=get(layer,'UVIndex').reshape(-1,3)[keep].ravel()
            if len(add):
                new,i=np.unique(add[:,:,6+2*uvnum:8+2*uvnum].reshape(-1,2).round(9),axis=0,return_inverse=True)
                idx=np.r_[idx,len(buf)+i];buf=np.vstack((buf,new))
            put(layer,'UV','d',buf);put(layer,'UVIndex','i',idx);uvnum+=1
        elif layer.name in ('LayerElementTangent','LayerElementBinormal') and rebuild:
            key=layer.name[len('LayerElement'):]+'s'
            existing=get(layer,key).reshape(-1,3,3)[keep]
            norm=add[:,:,3:6]*[1,-1,1]
            hint=np.broadcast_to([1.,0.,0.],norm.shape).copy();hint[abs(norm[:,:,0])>.9]=[0,1.,0]
            tan=unit(hint-norm*(hint*norm).sum(2,keepdims=True))
            put(layer,key,'d',np.concatenate((existing,tan if key=='Tangents' else np.cross(norm,tan))))
        elif layer.name=='LayerElementMaterial' and (rebuild or mat is not None):
            materials=m['mat'] if mat is None else mat
            if len(get(layer,'Materials'))>1:put(layer,'Materials','i',np.r_[materials[keep],extra_slots])
    dst=OUT/'model'/(row['part']+'.fbx');dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_bytes(geom.fx.write_bytes(doc))
    got=geom.f.batch_models(dst)[row.get('node',row['part'])]
    assert np.array_equal(got['corners'].reshape(-1,3),savedtri)
    actual_mat=m['mat'] if mat is None else mat
    assert np.array_equal(got['mat'],np.r_[actual_mat[keep],extra_slots])
    n=int(keep.sum())
    for k,uv in m['UV'].items():assert np.array_equal(uv.reshape(-1,3,2)[keep],got['UV'][k][:3*n].reshape(n,3,2))
    assert np.array_equal(got['N'][:n*3].reshape(-1,3,3)[~active[keep]],oldnorm[keep][~active[keep]])
    used=np.unique(savedtri)
    samples=got['V'][used]*AXIS
    witnesses=[samples[np.argmax(samples@d)].tolist() for d in [[1,.2,.3],[-1,-.3,0],[.3,-1,.4]]]
    moved=np.unique(face[active]) if active.any() else used
    witnesses2=(got['V'][moved[[0,-1]]]*AXIS).tolist()
    return dict(row,fbx=str(dst),sha256=game.digest(dst),parentFbx=row['sha256'],triangles=len(savedtri),
                sectionTriangles=dict(Counter(got['slots'][i] for i in got['mat'])),orientationWitnessesLocalCm=witnesses,crownWitness=witnesses2)

def plane(x):return 363.45+.080*(x+1005.)

def silver_aperture(m,row,p,mat,keep):
    # Cut the hull locally. The finishing edge sits on the cassette's flat metal
    # rim, leaving an exposed bearing surface before the five original vanes.
    loop=octagon(-1012.,-863.,-106.5,106.5,10.,10.)
    candidate=(mat==m['slots'].index('mat_0239'))&(p[:,:,0].max(1)>-1012)&(p[:,:,0].min(1)<-863)&(p[:,:,1].max(1)>-106.5)&(p[:,:,1].min(1)<106.5)&(p[:,:,2].min(1)>335.)
    attrs=np.concatenate((p,m['N'].reshape(-1,3,3)*[1,-1,1],*[uv.reshape(-1,3,2) for uv in m['UV'].values()]),axis=2)
    output=[];slots=[]
    def append(poly,slot,bend):
        poly=poly.copy()
        if bend:
            depth=offsets(poly[:,:2],loop)
            k=np.clip(depth/9.5,0.,1.);weight=k*k*(3.-2*k)
            poly[:,2]+=weight*(plane(poly[:,0])-.12-poly[:,2])
        for i in range(1,len(poly)-1):
            t=poly[[0,i,i+1]].copy()
            n=np.cross(t[1,:3]-t[0,:3],t[2,:3]-t[0,:3])
            if np.linalg.norm(n)<.00005:continue
            if bend:
                if n[2]<0:n=-n
                t[:,3:6]=unit(n)
            else:t[:,3:6]=unit(t[:,3:6])
            output.append(t);slots.append(slot)
    for i in np.flatnonzero(candidate):
        poly,rest=clip(attrs[i],loop)
        if poly is None or len(poly)<3:continue
        keep[i]=False
        for q in rest:append(q,mat[i],False)
        for d in [3.5,7.,9.5]:
            poly,strips=clip(poly,inset(loop,d))
            for q in strips:append(q,mat[i],True)
            if poly is None:break
    assert (~keep).sum()>100
    return output,slots

def hull_model(row):
    m=geom.f.batch_models(Path(row['fbx']))[KEY]
    tri=m['corners'].reshape(-1,3);xyz=m['V']*AXIS+row['pivotCm'];p=xyz[tri];mat=m['mat']
    world=xyz.copy();keep=np.ones(len(tri),bool)
    extra,slots=silver_aperture(m,row,p,mat,keep)
    stock=geom.f.batch_models(STOCK,{KEY})[KEY];roof=Roof(stock,row['pivotCm'])
    roof_z=lru_cache(maxsize=None)(roof.hit)
    outline=octagon(-411.,-145.,111.,332.,12.,10.)
    xx,yy,zz=xyz.T;yabs=abs(yy);q=np.column_stack((xx,yabs))
    d=offsets(q,outline)
    active=(d>-29)&(zz>275)&(xx< -131.5)
    vi=np.flatnonzero(active)
    deck=np.array([roof_z(x,y) for x,y in q[vi]])
    oldplane=374.-.063*(xx[vi]+406.)-.17*(yabs[vi]-113.)
    # A separate blue under-deck crosses the space below these banks in the
    # assembled ship. Keep their rigid sections close to the released height.
    # Form the local skin into a shallow seat around that installed hardware.
    seal=np.zeros(len(xyz),bool);core=seal.copy()
    for seam,finish in [(39497,40178),(40178,40891)]:
        assert np.all(mat[seam:seam+247]==m['slots'].index('K01_Graphite'))
        seal[np.unique(tri[seam:seam+247])]=True
        core[np.unique(tri[seam+247:finish])]=True
    inside=core|seal
    weight=taper.smoothstep((d[vi]+29.)/27.)
    weight*=np.where(yy[vi]<0,taper.smoothstep((-131.5-xx[vi])/8.),1.)
    recess=-2.4
    # Retain the original vane pitch. The high painted shoulder is pared back
    # before it rolls into the rim; the outer deck fades to its original rake.
    extra_roll=np.clip(zz[vi]-oldplane,0.,3.5)
    dz=(recess-extra_roll)*weight
    dz[(zz[vi]<deck-3.)&(d[vi]<-1.)]=0.
    dz[inside[vi]]=recess
    # Only the intake's own fittings and deck skin participate. Protect the
    # nearby sage access covers and the separate maintenance-cover mechanism.
    exterior_ids=np.unique(tri[np.isin(mat,[0,1,2,7])])
    allowed=inside[vi]|np.isin(vi,exterior_ids)
    xyz_active=vi[allowed];world[xyz_active,2]+=dz[allowed]
    # This existing narrow fold at the outboard return has three collinear
    # plan vertices. Preserve its middle vertex's signed relief on the new rake.
    i,j,k=tri[119372]
    f=np.dot(xyz[j,:2]-xyz[i,:2],xyz[k,:2]-xyz[i,:2])/np.linalg.norm(xyz[k,:2]-xyz[i,:2])**2
    assert 0.48<f<0.52 and abs(np.linalg.det(np.stack((xyz[j,:2]-xyz[i,:2],xyz[k,:2]-xyz[i,:2]))))<.001
    world[j,2]=xyz[j,2]+(1-f)*(world[i,2]-zz[i])+f*(world[k,2]-zz[k])
    trim=mat.copy()
    # The former outer frames become the colour of the skin around them.
    centres=p.mean(1)
    band=offsets(np.column_stack((centres[:,0],abs(centres[:,1]))),outline)
    painted=(mat==7)&(band> -8.)&(band<13.)&(centres[:,2]>278)&(centres[:,0]<-136.)
    trim[painted]=m['slots'].index('mat_0239')
    # Exclude the tapered central lid explicitly, including its fixed landing.
    assert np.array_equal(world[tri[30141:32449]],p[30141:32449])
    for start in [39497,40178]:
        v=np.unique(tri[start:start+247])
        lip=v[abs(zz[v]-(374.-.063*(xx[v]+406)-.17*(yabs[v]-113)))<.003]
        assert len(lip)>=50 and np.max(abs(world[lip,2]-zz[lip]-recess))<.003
    assert not np.any((np.abs(yy[xyz_active])>365)&(abs(world[xyz_active,2]-zz[xyz_active])>.01))
    out=record(row,m,world,keep,extra,slots,trim)
    return out,dict(frontBankSetDownCm=-recess,trimmedAftHullTriangles=int((~keep).sum()),
                    formedAftHullTriangles=len(extra),aftOpeningCm=[130.,194.],frontWells=2)

def silver_models():
    manifests=game.read(FINS_748/'geometry.json')['parts']
    pivots={v['id']:v['origin'] for v in game.read(landing.w.f.prior.art.LAB/'SourceData/import-manifest.json')['parts']}
    native=game.read(FINS_748/'reopen.json')
    rows={}
    for num in range(2467,2473):
        short=f'part_{num:05d}';key='batch_013_'+short
        if num==2467:
            info=game.read(ROOF_828/'roof/geometry.json')['parts'][short];src=ROOF_828/'roof'/info['fbx']
        else:info=manifests[short];src=FINS_748/'fbx'/(short+'.fbx')
        assert game.digest(src)==info['sha256']
        m=geom.f.batch_models(src,{short})[short]
        pivot=pivots[short];xyz=m['V']*AXIS+pivot;world=xyz.copy();tri=m['corners'].reshape(-1,3)
        keep=np.ones(len(tri),bool)
        if num==2467:
            assert len(keep)==302 and info['baseTriangles']==92
            # The native casing is seated in a formed opening. Remove the
            # superseded bolt-on flashing but retain the longitudinal deck joint.
            keep[92:188]=False
            vi=np.unique(tri[:92])
            assert not np.intersect1d(vi,np.unique(tri[188:])).size
        else:vi=np.arange(len(xyz))
        world[vi,2]+=plane(xyz[vi,0])-378.7
        slotAssets=dict(native[short]['materials'])
        row=dict(info,part=key,node=short,fbx=str(src),pivotCm=pivot,slotAssets=slotAssets,asset='/Game/Wayfarer/Meshes/'+key)
        rows[key]=record(row,m,world,keep,[],[])
    return rows

def build():
    parent=game.read(BASE/'recipe.json')['rows'][KEY]
    assert game.digest(Path(parent['fbx']))==parent['sha256']
    row,stats=hull_model(parent)
    rows={KEY:row,**silver_models()}
    game.write(OUT/'model/rows.json',rows);game.write(OUT/'geometry.json',stats)
    print(stats,flush=True)

def stage():
    rows=game.read(OUT/'model/rows.json');allowed={k:r['asset'] for k,r in rows.items()}
    src=(landing.prev.OUT/'native-import.py').read_text('utf8')
    guard=next(l for l in src.splitlines() if l.strip().startswith('assert path=='))
    native=OUT/'native-import.py';native.write_text(src.replace(guard,'    assert path=='+repr(allowed)+'[name]'),encoding='utf8')
    # The final 828 roof container supersedes the 867 experiment in this mount.
    priority=(ROOF_828,FINS_748,*landing.w.f.camera.mounted_parents(BASE),E/'K01NoseSkid976/legacy-materials')
    return landing.w.f.camera.stage(prior=BASE,out=OUT,here=HERE,layer='z'*180+'K01RoofVents_169_P',ancestors=priority,
        packages=list(allowed.values()),dependencies=sorted({v for r in rows.values() for v in r['slotAssets'].values()}),
        extra_recipe={'rows':rows},native_script=native)

def select_mount():
    # The released silver cassette also lives in an older numeric _828_P patch.
    # Only that cassette needs an override above 828. Keep the shared dorsal
    # hull on the normal priority track so later exterior work can replace it.
    root=Path(game.read(OUT/'selected-assets.json')['directory'])
    if (root/'split-priority.json').is_file(): return root
    row=game.read(root/'recipe.json')['rows']['batch_013_part_02467']
    part=row['asset']
    special='z'*181+'K01RoofCassette_829_P'
    final=OUT/'assets'/(root.name+'-seat')
    patch=final/'cassette'
    (patch/'bundle').mkdir(parents=True,exist_ok=True)
    if not (patch/'bundle/files.json').is_file():
        # Repackage the actual cooker output already accepted by stage().
        proof=game.read(root/'bundle/cook-safety.json')
        assert proof['exitCode']==0
        work=HERE.name+'_'+root.name
        cooked=game.lab/'Automation/Work'/work/'Windows/HostProject/Content'
        mapping=(root/'bundle/io.txt').read_text('utf8')
        for suffix in ['.uasset','.uexp','.ubulk']:
            f=(cooked/part[6:]).with_suffix(suffix)
            assert f.is_file() and str(f) in mapping
        game.write(patch/'asset.json',dict(asset=part,cookSinglePackageNoRefs=True))
        shutil.copy2(root/'bundle/cook-safety.json',patch/'bundle/cook-safety.json')
        game.bundle(patch,Path(part[6:]),work,assets_only=True,container_name=special)
    art=raking.rig.art
    art.packet(root/'bundle',patch/'bundle',final/'bundle')
    art.packet(BASE/'mounted',final/'bundle',final/'mounted')
    if not (final/'native').exists():
        shutil.copytree(root/'native',final/'native',copy_function=os.link)
    for evidence in ('create.json','reopen.json','recipe.json'):
        shutil.copy2(root/evidence,final/evidence)
    game.write(final/'split-priority.json',dict(source=str(root),cassette=part,priority=829))
    game.write(OUT/'selected-assets.json',dict(directory=str(final),base=str(BASE),cassettePriority=829))
    return final

def capture():
    landing.capture(OUT,BASE,taper.OUT)
    mounted=Path(game.read(OUT/'selected-assets.json')['directory'])
    # Both intake banks and the silver cassette need the same full-frame registration.
    for view,box,name in [('top',(356,240,748,512),'front-pair'),('stern',(320,300,493,376),'aft-cassette')]:
        pair=[Image.open(folder/'raking'/group.name/view/'ground.png').convert('RGB').crop(box) for folder,group in [(taper.OUT,BASE),(OUT,mounted)]]
        width=540;height=round(width*pair[0].height/pair[0].width)
        sheet=Image.new('RGB',(2*width+12,height+38),(24,29,30));draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
        for i,im in enumerate(pair):
            x=i*(width+12)
            draw.text((x+7,5),('改前','改后')[i],fill='white',font=font)
            sheet.paste(im.resize((width,height),Image.Resampling.LANCZOS),(x,38))
        sheet.save(OUT/(name+'.jpg'),quality=95,subsampling=0)

if __name__=='__main__':
    if sys.argv[1]=='model':build()
    else:
        if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        raking.rig.art.use_host_shell()
        with raking.rig.art.background_scope(OUT,task='Seat three dorsal grilles on K01'),acceptance_session():
            if sys.argv[1]=='stage':stage()
            elif sys.argv[1]=='capture':
                select_mount()
                capture()
            elif sys.argv[1]=='install':
                mount=Path(game.read(OUT/'selected-assets.json')['directory'])
                assert (mount/'split-priority.json').is_file()
                for view in ('top','stern'):
                    receipt=game.read(OUT/'raking'/mount.name/view/'capture_summary.json')
                    assert receipt['mountFilesSha256']==game.digest(mount/'mounted/files.json')
                landing.install(OUT,taper.OUT)
            else:raise ValueError(sys.argv[1])
