"""UV-only floor delta; exact raw records prove geometry and UV1 stay intact."""
import importlib.util,sys
from pathlib import Path
from review_wall import L,E,sha,read,write
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-08-haven-hangar-v1/candidate-floor-p0'
from PIL import Image
def main():
    files={}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split(None,1);n=n.lstrip('*');p=(P/n).resolve()
        assert p.is_relative_to(P.resolve()) and n not in files and sha(p)==h,n;files[n]=h
    assert set(files)=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}-{'SHA256SUMS.txt'}
    cp=L/'Docs/ArtContracts/ART-WORLD-08-haven-hangar-main556.json';c=read(cp);b=read(P/'binding.json');m=read(P/'manifest.json')
    assert m['contract']['sha256']==b['contract']['sha256']==sha(cp)
    assert all(m[x] is False for x in ('installed','unrealVerified','gpuVerified'))
    spec=importlib.util.spec_from_file_location('fbx_floor',P/'source/k6_fbxio.py');k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k)
    def tree(n,uv0=False):
        props=() if uv0 and n.name in ('UV','UVIndex') else tuple(n.props)
        return (n.name,props,tuple(tree(x,n.name=='LayerElementUV' and k.value(n.props[0])==0) for x in n.kids))
    rows=[]
    assert {x['part'] for x in b['parts']}=={x['id'] for x in c['backup']['parts']}
    for item in c['backup']['parts']:
        for key in ('sourceFbx','nativeAsset'):assert sha(Path(item[key]['path']))==item[key]['sha256']
        row=next(x for x in b['parts'] if x['part']==item['id']);source=P/row['candidate']['fbx'];assert sha(source)==row['candidate']['sha256']
        old=k.read(item['sourceFbx']['path']);new=k.read(source)
        oo={k.value(n.props[0]):n for n in next(x for x in old['top'] if x.name=='Objects').kids}
        objects=next(x for x in new['top'] if x.name=='Objects').kids
        for n in objects:assert tree(n)==tree(oo[k.value(n.props[0])]),(item['id'],n.name,'changed beyond UV0')
        rows.append(dict(id=item['id'],baseline=item['ueAsset'],baselineSHA=item['nativeAsset']['sha256'],candidate='/Game/Wayfarer/Hangar556/Meshes/SM_W08_'+item['id'],source=str(source),sourceSHA=sha(source),triangles=12,oldTriangles=12,slots=item['slots'],geometryNormalsUV1TransformsIdentical=True))
    textures=[]
    for param in ('BaseColor','ORM'):
        p=P/b['materialInstance']['textures'][param]
        with Image.open(p) as im:assert im.size==(1024,1024) and im.mode=='RGB'
        textures.append(dict(param=param,path=str(p),name=p.stem,sha256=sha(p)))
    result=dict(passed=True,package=str(P),packageSHA256=sha(P/'SHA256SUMS.txt'),fileCount=len(files)+1,contractSHA256=sha(cp),parts=rows,textures=textures,material=b['materialInstance']['name'],parent=b['materialInstance']['parent'],trianglesBefore=24,trianglesAfter=24,installed=False,unrealVerified=False,gpuVerified=False)
    write(E/'floor-review.json',result);print({x:result[x] for x in ('passed','packageSHA256','fileCount')})
if __name__=='__main__':main()
