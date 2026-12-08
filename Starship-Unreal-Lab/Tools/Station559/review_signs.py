"""Read-only delta review: three UV-only guide blades and one small atlas."""
import importlib.util,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
from review_main import L,G,E,C,read,sha,write
P=G/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-09-outer-hub-interior-v1/candidate-signs-p0'
def main():
    assert sha(P/'SHA256SUMS.txt')=='7f3618477f9ad55ef51ad95b4712e277c7f0043f18cc7d449889a9a7f0932e73'
    files={}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split(None,1);n=n.lstrip('*');p=(P/n).resolve()
        assert p.is_relative_to(P.resolve()) and sha(p)==h and n not in files;files[n]=h
    assert set(files)=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}-{'SHA256SUMS.txt'}
    b=read(P/'binding.json');assert b['contract']['sha256']==sha(C)
    spec=importlib.util.spec_from_file_location('sign559raw',P.parent/'candidate-main-p0/source/k6_fbxio.py');k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k)
    arr=lambda n,key:k.value(n.one(key).props[0])
    parts=[];materials={};expected={}
    assembly=read(L/'Content/Station434/Data/assembly.json')['pieces']
    for row in b['rows']:
        assert next(x for x in assembly if x['id']==row['instance'])==row['assembly']
        for item in row['installed'].values():
            if isinstance(item,dict):assert sha(Path(item['path']))==item['sha256']
        src=Path(row['installed']['sourceFbx']['path']);path=P/row['candidate']['fbx'];assert sha(path)==row['candidate']['sha256']
        a,z=k.read(src),k.read(path);before={n:v.props for n,v in k.walk(a['top'])};after={n:v.props for n,v in k.walk(z['top'])}
        assert before.keys()==after.keys()
        changes=sorted(n for n in before if before[n]!=after[n]);assert changes==row['candidate']['changedProperties']
        o=next(n for n in z['top'] if n.name=='Objects');g=o.one('Geometry');v=arr(g,'Vertices').reshape(-1,3)
        ix=arr(g,'PolygonVertexIndex');assert np.all(ix[2::3]<0);ix=np.where(ix<0,-ix-1,ix).reshape(-1,3)
        sm=arr(g.one('LayerElementMaterial'),'Materials');ul=g.one('LayerElementUV');uv=arr(ul,'UV').reshape(-1,2)[arr(ul,'UVIndex')].reshape(-1,3,2)
        oldg=next(n for n in a['top'] if n.name=='Objects').one('Geometry');oldu=oldg.one('LayerElementUV');oldUV=arr(oldu,'UV').reshape(-1,2)[arr(oldu,'UVIndex')].reshape(-1,3,2)
        assert np.array_equal(oldUV[sm==0],uv[sm==0]) and np.isfinite(uv).all()
        nm=g.one('LayerElementNormal');nn=arr(nm,'Normals').reshape(-1,3)[arr(nm,'NormalsIndex')].reshape(-1,3,3)
        tris=v[ix]*np.array([1.,-1.,1.]);nn*=np.array([1.,-1.,1.]);uv[:,:,1]=1-uv[:,:,1]
        # Display UVs select only the requested third, including front and back faces.
        mask=sm==1;assert uv[mask,:,1].min()>=row['row']/3-1e-6 and uv[mask,:,1].max()<=(row['row']+1)/3+1e-6
        name=path.stem;expected[name]=dict(triangles=tris.tolist(),normals=nn.tolist(),uv=uv.tolist(),slots=sm.tolist())
        mat=row['slots'][1]['materialInstance'];materials[Path(mat['path']).name]=dict(path=mat['path'],parent=mat['parent'],textures=mat['textures'],scalars={x:mat[x] for x in ('Tint','RoughnessScale','MetallicScale','NormalStrength')})
        parts.append(dict(name=name,source=str(path),sourceSHA=sha(path),baseline=row['installed']['ueAsset'],baselineSHA=row['installed']['nativeAsset']['sha256'],
                          candidate=row['candidate']['suggestedAsset'],slots=[s['slot'] for s in row['slots']],materials=['/Game/Station434/Materials/MI_W05_GreyDark',mat['path']],
                          triangles=len(ix),nativeMin=tris.reshape(-1,3).min(0).tolist(),nativeMax=tris.reshape(-1,3).max(0).tolist(),geometryAndNormalsUnchanged=True))
    atlas=P/b['atlas']['file'];assert sha(atlas)==b['atlas']['sha256']
    with Image.open(atlas) as im:assert im.size==(512,256) and im.mode in ('RGB','RGBA')
    write(E/'signs-review.json',dict(passed=True,package=str(P),packageSHA256=sha(P/'SHA256SUMS.txt'),parts=parts,materialInstances=materials,rows=b['rows'],
          textures=[dict(path=str(atlas),sha256=sha(atlas),name=atlas.stem,param='BaseColor',size=[512,256])],
          sharedDependencies=['/Game/Station434/Materials/MI_W05_GreyDark'],installed=False,unrealVerified=False,gpuVerified=False))
    write(E/'signs-native-expected.json',expected);print(json.dumps(dict(passed=True,files=len(files)+1,uvOnly=3,textures=1)))
if __name__=='__main__':main()
