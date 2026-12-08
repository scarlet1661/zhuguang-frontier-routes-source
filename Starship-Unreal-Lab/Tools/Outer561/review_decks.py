"""Only the two new deck UV/texture changes; reuse the main package admission."""
from review import *
def main():
    D=P.parent/'candidate-decks-p0';b=read(D/'binding.json');c=read(C)
    assert sha(D/'SHA256SUMS.txt')=='47421269594e47895912f76803640ac91774464cdf208281d35d4ceba42bc2aa'
    files={}
    for line in (D/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
        h,n=line.split(None,1);n=n.lstrip('*');p=(D/n).resolve()
        assert p.is_relative_to(D.resolve()) and sha(p)==h;files[n]=h
    assert set(files)|{'SHA256SUMS.txt'}=={p.relative_to(D).as_posix() for p in D.rglob('*') if p.is_file()}
    assert b['contract']['sha256']==sha(C)
    parts=[];expected={}
    for row in b['rows']:
        r=next(x for x in c['scope']['parts'] if x['id']==row['instance']);assert r['group']=='backup'
        for key in ('source','installed'):assert sha(Path(r[key]['path']))==r[key]['sha256']
        p=D/row['candidate']['fbx'];assert sha(p)==row['candidate']['sha256']
        a,z=unpack(Path(r['source']['path'])),unpack(p)
        assert fp(a['objects'],('UV',))==fp(z['objects'],('UV',))
        assert np.allclose(z['uv'],a['uv']*(400/2400),rtol=0,atol=1e-6)
        native=z['tris']*np.array([1.,-1.,1.]);nn=z['normals']*np.array([1.,-1.,1.]);uv=z['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
        expected[row['piece']]=dict(triangles=native.tolist(),normals=nn.tolist(),uv=uv.tolist(),slots=z['slots'].tolist())
        parts.append(dict(name=row['piece'],source=str(p),sourceSHA=sha(p),baseline=r['activeAsset'],baselineSHA=r['installed']['sha256'],candidate=row['candidate']['suggestedAsset'],
            slots=r['slots'],materials=[x['candidate'] for x in row['slots']],triangles=len(z['tris']),oldTriangles=len(a['tris']),sourceSolids=0,uvOnly=True,
            nativeMin=native.reshape(-1,3).min(0).tolist(),nativeMax=native.reshape(-1,3).max(0).tolist()))
    textures=[]
    for param,rel in b['materialInstance']['textures'].items():
        if rel.startswith('/Engine/'):continue
        p=D/rel
        with Image.open(p) as im:assert im.size==(1024,1024) and im.mode=='RGB'
        textures.append(dict(name=p.stem,path=str(p),sha256=sha(p),param=param,size=1024))
    result=dict(passed=True,package=str(D),packageSHA256=sha(D/'SHA256SUMS.txt'),files=len(files)+1,contractSHA256=sha(C),parts=parts,textures=textures,
        materialInstances={'MI_W10_Deck':b['materialInstance']},rows=b['rows'],netAddedTriangles=0,installed=False,unrealVerified=False,gpuVerified=False)
    write(E/'decks-review.json',result);write(E/'decks-native-expected.json',expected)
    r=read(E/'main-review.json');r['parts']+=parts;r['textures']+=textures;r['materialInstances'].update(result['materialInstances']);r['rows']+=b['rows']
    r['additionalPackage']=dict(path=str(D),sha256=sha(D/'SHA256SUMS.txt'));write(E/'combined-review.json',r)
    expected.update(read(E/'native-expected.json'));write(E/'combined-native-expected.json',expected)
    print('Decks: only UV array changed; combined 8 meshes, 5 textures, 3 private MI.')
if __name__=='__main__':main()
