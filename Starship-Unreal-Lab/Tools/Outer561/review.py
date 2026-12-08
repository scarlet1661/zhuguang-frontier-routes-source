"""Read-only admission: compare the actual FBX to the locked installed sources."""
import hashlib, importlib.util, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
G = L.parent
P = G/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1/candidate-main-p0'
E = L/'Automation/Evidence/Outer561'
C = L/'Docs/ArtContracts/ART-WORLD-10-outer-hub-exterior-main561.json'
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
sp=importlib.util.spec_from_file_location('outer561_fbx',P/'source/k6_fbxio.py')
k=importlib.util.module_from_spec(sp);sp.loader.exec_module(k)
def fp(n, skip=()):
    return (n.name,tuple(n.props[1:] if n.name in ('Model','Material','Geometry') else n.props),tuple(fp(x,skip) for x in n.kids if x.name not in skip))
def arr(n,key): return k.value(n.one(key).props[0])
def unpack(p):
    d=k.read(p);o=next(x for x in d['top'] if x.name=='Objects');g=o.one('Geometry')
    v=arr(g,'Vertices').reshape(-1,3);ix=arr(g,'PolygonVertexIndex')
    assert len(ix)%3==0 and np.all(ix[2::3]<0)
    ix=np.where(ix<0,-ix-1,ix).reshape(-1,3)
    n=g.one('LayerElementNormal');norm=arr(n,'Normals').reshape(-1,3)
    assert k.value(n.one('MappingInformationType').props[0])==b'ByPolygonVertex'
    if n.find('NormalsIndex'):norm=norm[arr(n,'NormalsIndex')]
    uv=g.find('LayerElementUV');assert len(uv)==1
    u=arr(uv[0],'UV').reshape(-1,2)[arr(uv[0],'UVIndex')].reshape(-1,3,2)
    lm=g.one('LayerElementMaterial');si=arr(lm,'Materials')
    if k.value(lm.one('MappingInformationType').props[0])==b'AllSame':si=np.full(len(ix),si[0])
    return dict(objects=o,g=g,model=o.one('Model'),vertices=v,indices=ix,tris=v[ix],normals=norm.reshape(-1,3,3),uv=u,slots=si,
                materials=o.find('Material'),names=[k.value(x.props[1]).split(b'\0')[0].decode() for x in o.find('Material')])
def source_solids(a):
    todo=set(range(len(a['indices'])));solids=[]
    while todo:
        first=todo.pop();fs={first};vs=set(a['indices'][first]);more=True
        while more:
            more={i for i in todo if vs.intersection(a['indices'][i])}
            for i in more:vs.update(a['indices'][i])
            fs.update(more);todo.difference_update(more)
        assert len(fs)==12 and len(vs)==8
        t=a['tris'][list(fs)];center=a['vertices'][list(vs)].mean(0)
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
        n*=np.where(np.sum(n*(center-t[:,0]),axis=1)>0,-1.,1.)[:,None]
        assert np.max(np.einsum('pfa,fa->pf',a['vertices'][list(vs)][:,None,:]-t[None,:,0,:],n))<1e-6
        ss=set(a['slots'][list(fs)]);assert len(ss)==1
        solids.append((t[:,0],n,ss.pop()))
    return solids
def main():
    assert sha(P/'SHA256SUMS.txt')=='ee14d23cea3c5a7a3426d6aea7f254a0c8f98837c9514bae8073adc83612f2bb'
    listed={}
    for line in (P/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
        h,n=line.split(None,1);n=n.lstrip('*');q=(P/n).resolve()
        assert q.is_relative_to(P.resolve()) and sha(q)==h,n
        listed[n]=h
    assert set(listed)|{'SHA256SUMS.txt'}=={x.relative_to(P).as_posix() for x in P.rglob('*') if x.is_file()}
    b=read(P/'binding.json');c=read(C);assert b['contract']['sha256']==sha(C)
    parts=[];seen=set();expected={}
    for row in b['rows']:
        r=next(x for x in c['scope']['parts'] if x['id']==row['instance'])
        assert r['group']=='main'
        for key in ('source','installed'):assert sha(Path(r[key]['path']))==r[key]['sha256']
        assert row['installed']['source']==r['source'] and row['installed']['native']==r['installed']
        if row['piece'] in seen:continue
        seen.add(row['piece']);src=P/row['candidate']['fbx'];assert sha(src)==row['candidate']['sha256']
        a,z=unpack(Path(r['source']['path'])),unpack(src)
        assert fp(a['model'])==fp(z['model']) and a['names']==z['names']==r['slots']
        assert [fp(x) for x in a['materials']]==[fp(x) for x in z['materials']]
        assert np.isfinite(z['tris']).all() and np.isfinite(z['uv']).all()
        solids=[]
        if row['mode']=='uv-only':
            assert fp(a['g'],('UV','UVIndex','Tangents','Binormals'))==fp(z['g'],('UV','UVIndex','Tangents','Binormals'))
            gi=a['names'].index('MI_W04_GreyGlass')
            assert np.array_equal(a['uv'][a['slots']==gi],z['uv'][z['slots']==gi])
        else:
            solids=source_solids(a)
            for ti,(tri,si) in enumerate(zip(z['tris'],z['slots'])):
                assert any(si==ss and np.max(np.einsum('pfa,fa->pf',tri[:,None,:]-points[None,:,:],n))<1e-5 for points,n,ss in solids),(row['piece'],ti,'outside original solid')
            edges=Counter()
            for tri in z['tris']:
                for v,w in zip(tri,np.roll(tri,-1,axis=0)):edges[(tuple(v.round(5)),tuple(w.round(5)))]+=1
            assert all(n==edges[(w,v)] for (v,w),n in edges.items()),row['piece']
        normals=np.cross(z['tris'][:,1]-z['tris'][:,0],z['tris'][:,2]-z['tris'][:,0]);area=np.linalg.norm(normals,axis=1)
        assert np.all(area>1e-7);normals/=area[:,None]
        dot=float(np.min(np.sum(normals[:,None,:]*z['normals'],axis=2)))
        if row['mode']=='uv-only':
            # Tower has inherited smooth corners; compare the original normals,
            # not a new flat-shading requirement. Geometry subtree is also locked.
            assert np.array_equal(a['normals'],z['normals']) and dot>0
        else:assert dot>.999
        err=float(max(np.abs(a['vertices'].min(0)-z['vertices'].min(0)).max(),np.abs(a['vertices'].max(0)-z['vertices'].max(0)).max()));assert err<1e-5
        native=z['tris']*np.array([1.,-1.,1.]);nn=z['normals']*np.array([1.,-1.,1.]);uv=z['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
        expected[row['piece']]=dict(triangles=native.tolist(),normals=nn.tolist(),uv=uv.tolist(),slots=z['slots'].tolist())
        mats=[x['candidate'] if not x['candidate'].startswith('KEEP ') else '/Game/World428/Materials/MI_W04_GreyGlass' for x in row['slots']]
        parts.append(dict(name=row['piece'],source=str(src),sourceSHA=sha(src),baseline=r['activeAsset'],baselineSHA=r['installed']['sha256'],candidate=row['candidate']['suggestedAsset'],
                          slots=r['slots'],materials=mats,triangles=len(z['tris']),oldTriangles=len(a['tris']),sourceSolids=len(solids),boundsErrorCm=err,normalMinDot=dot,uvOnly=row['mode']=='uv-only',
                          nativeMin=native.reshape(-1,3).min(0).tolist(),nativeMax=native.reshape(-1,3).max(0).tolist()))
    assert len(parts)==6 and sum(x['triangles']-x['oldTriangles'] for x in parts)==400
    textures=[]
    for param,rel in next(iter(b['materialInstances'].values()))['textures'].items():
        p=P/rel
        with Image.open(p) as im:assert im.size==(2048,2048) and im.mode in ('RGB','RGBA')
        textures.append(dict(name=p.stem,path=str(p),sha256=sha(p),param=param,size=2048))
    result=dict(passed=True,package=str(P),packageSHA256=sha(P/'SHA256SUMS.txt'),files=len(listed)+1,contractSHA256=sha(C),parts=parts,textures=textures,
                materialInstances=b['materialInstances'],sharedDependencies=['/Game/World428/Materials/MI_W04_GreyGlass'],rows=b['rows'],netAddedTriangles=400,
                sourceSolids=sum(x['sourceSolids'] for x in parts),installed=False,unrealVerified=False,gpuVerified=False,personalSaveAccessed=False,
                visualReview='CPU: visible facade/plinth/cargo-door layering at berth, only small arrival change. Reused large units are flat placeholders in CPU comparison. Ordinary view pending.')
    write(E/'main-review.json',result);write(E/'native-expected.json',expected)
    print(json.dumps(dict(passed=True,files=result['files'],meshes=6,added=400,sourceSolids=result['sourceSolids'])))
if __name__=='__main__':main()
