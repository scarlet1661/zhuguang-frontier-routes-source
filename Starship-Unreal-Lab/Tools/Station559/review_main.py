"""Independent admission of frozen north-station detail, using raw source solids."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
G = L.parent
P = G/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-09-outer-hub-interior-v1/candidate-main-p0'
E = L/'Automation/Evidence/Station559'
C = L/'Docs/ArtContracts/ART-WORLD-09-outer-hub-interior-main559.json'
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v): p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def resolve(p): return (P if p.startswith(('fbx/','textures/')) else G)/p

def main():
    b,c = read(P/'binding.json'),read(C)
    assert sha(P/'SHA256SUMS.txt')=='f6f1f9ffabdb2f91a3f3769941a4d4a9dc8e4067d62959a665258c17d2d7a04e'
    assert b['contract']['sha256']==sha(C)
    spec=importlib.util.spec_from_file_location('station559_reader',Path(__file__).with_name('check_views.py'))
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    spec=importlib.util.spec_from_file_location('raw559',helper.READER)
    k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k)
    # MAIN430 was re-exported: numeric object IDs are not transforms or material data.
    def fp(n): return (n.name,tuple(n.props[1:] if n.name in ('Model','Material') else n.props),tuple(fp(x) for x in n.kids))
    def array(n,key):return k.value(n.one(key).props[0])
    def unpack(path):
        d=k.read(path);o=next(n for n in d['top'] if n.name=='Objects')
        g=o.one('Geometry');m=o.one('Model');v=array(g,'Vertices').reshape(-1,3)
        ix=array(g,'PolygonVertexIndex');assert np.all(ix[2::3]<0) and len(ix)%3==0
        ix=np.where(ix<0,-ix-1,ix).reshape(-1,3)
        nm=g.one('LayerElementNormal');norm=array(nm,'Normals').reshape(-1,3)
        if nm.find('NormalsIndex'):norm=norm[array(nm,'NormalsIndex')]
        assert k.value(nm.one('MappingInformationType').props[0])==b'ByPolygonVertex'
        lm=g.one('LayerElementMaterial');sm=array(lm,'Materials')
        if k.value(lm.one('MappingInformationType').props[0])==b'AllSame':sm=np.full(len(ix),sm[0])
        ul=g.find('LayerElementUV');assert len(ul)==1 and k.value(ul[0].one('Name').props[0])==b'UV0'
        uv=array(ul[0],'UV').reshape(-1,2)[array(ul[0],'UVIndex')].reshape(-1,3,2)
        return dict(doc=d,model=m,vertices=v,indices=ix,tris=v[ix],normals=norm.reshape(-1,3,3),uv=uv,slots=sm,
                    materials=o.find('Material'),names=[k.value(x.props[1]).split(b'\0')[0].decode() for x in o.find('Material')])
    parts=[];expected={};seen=set()
    for row in b['rows']:
        item=next(x for x in c['main']['parts'] if x['id']==row['instance'])
        assert row['assembly']==item['assembly']
        for key in ('sourceFbx','nativeAsset'):assert sha(Path(item[key]['path']))==item[key]['sha256']
        if row['piece'] in seen:continue
        seen.add(row['piece']);path=resolve(row['candidate']['fbx']);assert sha(path)==row['candidate']['sha256']
        old,new=unpack(Path(item['sourceFbx']['path'])),unpack(path)
        assert fp(old['model'])==fp(new['model']) and old['names']==new['names']==item['slots']
        assert [fp(x) for x in old['materials']]==[fp(x) for x in new['materials']]
        assert np.isfinite(new['tris']).all() and np.isfinite(new['uv']).all()
        # Source boxes have separate vertex connectivity. Derive their volumes from
        # original FBX topology, independently of the author's regenerated layout.
        groups=[];unused=set(range(len(old['indices'])))
        while unused:
            first=unused.pop();fs={first};verts=set(old['indices'][first]);more=True
            while more:
                ns={i for i in unused if verts.intersection(old['indices'][i])};more=bool(ns)
                for i in ns:verts.update(old['indices'][i])
                fs.update(ns);unused.difference_update(ns)
            vv=old['vertices'][list(verts)];lo,hi=vv.min(0),vv.max(0)
            assert len(verts)==8 and len(fs)==12 and np.all(hi>lo)
            assert all(all(x[a] in (lo[a],hi[a]) for a in range(3)) for x in vv)
            slots=set(old['slots'][list(fs)]);assert len(slots)==1
            groups.append((lo,hi,next(iter(slots))))
        for t,s in zip(new['tris'],new['slots']):
            assert any(s==ss and np.all(t>=lo-1e-6) and np.all(t<=hi+1e-6) for lo,hi,ss in groups),(row['piece'],'outside source solid')
        normal=np.cross(new['tris'][:,1]-new['tris'][:,0],new['tris'][:,2]-new['tris'][:,0])
        area=np.linalg.norm(normal,axis=1);assert np.all(area>1e-8)
        normal/=area[:,None];assert np.min(np.sum(new['normals']*normal[:,None,:],axis=2))>.99999
        # Position edges, not FBX split vertices: every directed boundary cancels.
        edges=Counter()
        for t in new['tris']:
            for a,z in zip(t,np.roll(t,-1,axis=0)):
                a,z=tuple(a.round(6)),tuple(z.round(6));edges[(a,z)]+=1
        assert all(n==edges[(z,a)] for (a,z),n in edges.items()),(row['piece'],'open or reversed boundary')
        lo,hi=old['vertices'].min(0),old['vertices'].max(0)
        err=float(max(np.abs(new['vertices'].min(0)-lo).max(),np.abs(new['vertices'].max(0)-hi).max()))
        assert err<1e-6
        floor='Floor_' in row['piece']
        if floor:
            assert np.array_equal(old['vertices'],new['vertices']) and np.array_equal(old['indices'],new['indices'])
            assert np.array_equal(old['normals'],new['normals']) and np.array_equal(old['slots'],new['slots'])
        native=new['tris']*np.array([1.,-1.,1.]);nn=new['normals']*np.array([1.,-1.,1.]);uv=new['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
        expected[row['piece']]=dict(triangles=native.tolist(),normals=nn.tolist(),uv=uv.tolist(),slots=new['slots'].tolist())
        parts.append(dict(name=row['piece'],source=str(path),sourceSHA=sha(path),baseline=item['ueAsset'],baselineSHA=item['nativeAsset']['sha256'],
                          candidate=row['suggestedAsset'],slots=item['slots'],materials=[x['candidate'] for x in row['slots']],
                          triangles=len(new['tris']),oldTriangles=len(old['tris']),sourceSolids=len(groups),insideOriginalSolids=True,
                          closedOrientedBoundary=True,boundsErrorCm=err,uvChannels=1,reusedFloor=floor,
                          nativeMin=native.reshape(-1,3).min(0).tolist(),nativeMax=native.reshape(-1,3).max(0).tolist()))
    assert len(parts)==11 and sum(p['triangles']-p['oldTriangles'] for p in parts)==576
    textures={}
    for mi in b['materialInstances'].values():
        for param,name in mi['textures'].items():
            p=resolve(name)
            if p.stem in textures:continue
            size=1024 if 'T_W05' in p.stem else 2048
            with Image.open(p) as im:
                assert im.size==(size,size) and im.mode in ('RGB','RGBA')
            if 'textureSha256' in mi:assert sha(p)==mi['textureSha256']['textures/'+p.name]
            textures[p.stem]=dict(path=str(p),sha256=sha(p),name=p.stem,param=param,size=size)
    assert len(textures)==6
    result=dict(passed=True,package=str(P),packageSHA256=sha(P/'SHA256SUMS.txt'),contractSHA256=sha(C),parts=parts,textures=list(textures.values()),
                materialInstances=b['materialInstances'],rows=b['rows'],netAddedTriangles=576,sourceSolids=sum(x['sourceSolids'] for x in parts),
                baselineAssemblySHA=sha(L/'Content/Station434/Data/assembly.json'),
                visualReview='Four CPU images reviewed: visible wall/ceiling seams, lower guard and counter bevels; floor reused. Native lighting/mips pending.',
                installed=False,unrealVerified=False,gpuVerified=False,personalSaveAccessed=False)
    write(E/'main-review.json',result);write(E/'native-expected.json',expected)
    print(json.dumps(dict(passed=True,meshes=len(parts),textures=len(textures),added=576,sourceSolids=result['sourceSolids'])))

if __name__=='__main__':main()
