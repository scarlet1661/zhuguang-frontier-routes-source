"""Refit interior vertices to a minimum-bend sheet with the original rim held fixed."""
from geometry import *
import shutil
import os
from Workflow.resource_budget import acceptance_session

PICKS={'SM_K01_ForwardShell829':[('wide-survey',1664),('wide-survey',70067)],
       'part_02488':[('survey',9216)],'part_02487':[('wide-survey',19919)]}

def refit(v,tri,r):
    inside=np.array(r['inside'])
    bound=np.array(r['perimeter'])
    faces=tri[r['faceIds']]
    allv,local=np.unique(faces,return_inverse=True)
    faces=local.reshape(-1,3)
    p=v[allv]
    origin=v[bound].mean(0)
    _,_,basis=np.linalg.svd(v[bound]-origin,full_matrices=False)
    normal=basis[-1]
    h=(p-origin)@normal
    xy=(p-origin)@basis[:2].T
    lap=np.zeros((len(allv),len(allv)))
    for face in faces:
        for a,b,c in (face,np.roll(face,1),np.roll(face,2)):
            u,vv=xy[b]-xy[a],xy[c]-xy[a]
            cross=abs(u[0]*vv[1]-u[1]*vv[0])
            assert cross>1.e-7
            cot=(u@vv)/cross
            lap[b,b]+=cot;lap[c,c]+=cot;lap[b,c]-=cot;lap[c,b]-=cot
    ii=np.searchsorted(allv,inside);bb=np.searchsorted(allv,bound)
    target=np.linalg.solve(lap[np.ix_(ii,ii)],-lap[np.ix_(ii,bb)]@h[bb])
    return inside,(target-h[ii])[:,None]*normal

def make():
    rows=sources(); updated={};report={}
    for key,places in PICKS.items():
        row=rows[key].copy();m,v,tri,n,size,rev=surface(row,key)
        if key=='part_02487':
            # Skin941 kept the RubRail mesh and replaced these section materials.
            owner=w.OUT.parent/'K01HullSkin941/assets/e464549cd9a8'
            old=g.read(owner/'recipe.json')['meshes'][key]
            stock=w.OUT.parent/'K01RubRail887/assets/251a6bd8f66f/native/K01ShellMatch830'/(key+'.uasset')
            assert g.digest(stock)==old['source'] and row['slotAssets']==old['materials']
            row['slotAssets']={**old['materials'],**old['overrides']}
        delta=np.zeros_like(v);report[key]=[]
        keep_authored=np.zeros(len(tri),bool)
        for folder,face in places:
            region=next(q for q in g.read(OUT/folder/(key+'.json')) if q['face']==face)
            ii,d=refit(v,tri,region)
            # Other sheets cannot silently share the interior of a repaired face.
            others=np.ones(len(tri),bool);others[region['faceIds']]=False
            assert not np.any(np.isin(tri[others],ii)),(key,face,'shared interior')
            assert np.max(abs(delta[ii]))==0
            delta[ii]=d
            if key=='SM_K01_ForwardShell829':
                keep_authored[region['faceIds']]=True
            _,remain=refit(v+delta,tri,region)
            report[key].append(dict(face=face,location=region['point'],spanCm=region['span'],surroundingVertices=len(region['perimeter']),
                innerVertices=len(ii),maxFairingMm=round(float(np.linalg.norm(d,axis=1).max()*10),4),
                maxResidualMm=round(float(np.linalg.norm(remain,axis=1).max()*10),5)))
        moved=np.linalg.norm(delta[rev],axis=1)>1.e-10
        verts=m['V'].copy()
        verts[moved]+=delta[rev[moved]]/[100,-100,100]
        assert np.array_equal(verts.min(0),m['V'].min(0)) and np.array_equal(verts.max(0),m['V'].max(0))
        ids=m['corners'].reshape(-1,3)
        # The ivory return has an existing continuous highlight into its border.
        # Rotating its shading one triangle at a time produced a visible diagonal
        # in Shipping despite the improved vertex positions.
        use=moved[ids].any(1)
        before=m['V'][ids[use]]; after=verts[ids[use]]
        def normals(p):
            a=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            return a/np.linalg.norm(a,axis=1)[:,None]
        a=normals(before); b=normals(after)
        cos=(a*b).sum(1)
        assert cos.min()>.93
        # Carry the existing shading by the actual geometric rotation per triangle.
        ax=np.cross(a,b)[:,None,:]
        original=m['N'].reshape(-1,3,3)
        ns=original[use]
        projected=ns+np.cross(ax,ns)+np.cross(ax,np.cross(ax,ns))/(1+cos[:,None,None])
        projected[keep_authored[use]]=ns[keep_authored[use]]
        src=Path(row['fbx']);doc=fx.read(src)
        geo=next(t for t in doc['top'] if t.name=='Objects').one('Geometry')
        geo.one('Vertices').props[0]=fx.array('d',verts.ravel())
        layer=geo.one('LayerElementNormal')
        ind=fx.value(layer.one('NormalsIndex').props[0]).reshape(-1,3).copy()
        raw=fx.value(layer.one('Normals').props[0]).reshape(-1,3)
        extra,inverse=np.unique(projected.reshape(-1,3),axis=0,return_inverse=True)
        if not np.all(keep_authored[use]):
            ind[use]=len(raw)+inverse.reshape(-1,3)
            layer.one('NormalsIndex').props[0]=fx.array('i',ind.ravel())
            layer.one('Normals').props[0]=fx.array('d',np.r_[raw,extra].ravel())
        path=OUT/'model'/src.name;path.parent.mkdir(exist_ok=True)
        path.write_bytes(fx.write_bytes(doc))
        saved=f.batch_models(path,{key})[key]
        assert np.array_equal(saved['V'],verts) and np.array_equal(saved['V'][~moved],m['V'][~moved])
        assert all(np.array_equal(m[k],saved[k]) for k in ('sizes','corners','mat'))
        assert saved['slots']==m['slots'] and all(np.array_equal(x,saved['UV'][k]) for k,x in m['UV'].items())
        assert np.array_equal(original[~use],saved['N'].reshape(-1,3,3)[~use])
        targets=np.flatnonzero(np.linalg.norm(delta,axis=1)>1.e-10)
        updated[key]=dict(row,baseSha256=row['sha256'],fbx=str(path),sha256=g.digest(path),
                          correctedLocalCm=(v[targets]+delta[targets]-row['pivotCm']).round(6).tolist())
    g.write(OUT/'model/rows.json',updated);g.write(OUT/'measurements.json',report)
    print(report,flush=True)

def stage():
    from raking import BASE
    rows=g.read(OUT/'model/rows.json')
    previous=OUT/'assets/0cfd2093b9bf'
    layer='z'*175+'K01FairSheets_164_P'
    if previous.is_dir() and (previous/'bundle/files.json').is_file():
        earlier=g.read(previous/'recipe.json')['rows']
        rows={name:row for name,row in rows.items() if earlier[name]['sha256']!=row['sha256']}
        assert set(rows)=={'SM_K01_ForwardShell829'}
        BASE=previous
        layer='z'*176+'K01ForwardSheetShading_165_P'
    allowed={k:r['asset'] for k,r in rows.items()}
    source=(w.OUT/'native-planes.py').read_text('utf8')
    line=next(l for l in source.splitlines() if l.strip().startswith('assert path=='))
    source=source.replace(line,'    assert path=='+repr(allowed)+'[name]')
    source=source.replace('sections={};errors=[1e9]*3','points=row["orientationWitnessesLocalCm"]+row["correctedLocalCm"];sections={};errors=[1.e9]*len(points)')
    source=source.replace('enumerate(row["orientationWitnessesLocalCm"])','enumerate(points)')
    native=OUT/'native-import.py';native.write_text(source,encoding='utf8')
    ancestors=(*w.f.camera.mounted_parents(BASE),w.OUT.parent/'K01NoseSkid976/legacy-materials')
    mount=w.f.camera.stage(prior=BASE,out=OUT,here=Path(__file__).parent,layer=layer,
        ancestors=ancestors,packages=list(allowed.values()),dependencies=sorted({p for r in rows.values() for p in r['slotAssets'].values()}),
        extra_recipe={'rows':rows},native_script=native)
    print(mount,flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:make()
    else:
        if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        w.f.prior.art.use_host_shell()
        with w.f.prior.art.background_scope(OUT,task='Native import and cook measured panel fairing'),acceptance_session():stage()
